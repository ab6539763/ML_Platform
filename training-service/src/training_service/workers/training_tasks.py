"""Celery 异步训练任务。"""

import io
import json
import os
import tempfile
import uuid
from datetime import UTC, datetime

import httpx
import pandas as pd
from minio import Minio

from algorithm_zoo import get_algorithm
from algorithm_zoo.base import TrainContext
from training_service.services.metrics_publisher import MetricsPublisher
from training_service.services.sync_db import (
    get_sync_session_factory,
    save_checkpoint,
    save_metric,
    update_job_status,
)
from training_service.workers.celery_app import celery_app


def _settings() -> dict:
    return {
        "redis_url": os.getenv("REDIS_URL", "redis://localhost:6379/0"),
        "data_service_url": os.getenv("DATA_SERVICE_URL", "http://localhost:8001"),
        "minio_endpoint": os.getenv("MINIO_ENDPOINT", "localhost:9000"),
        "minio_access_key": os.getenv("MINIO_ACCESS_KEY", "minioadmin"),
        "minio_secret_key": os.getenv("MINIO_SECRET_KEY", "minioadmin"),
        "minio_bucket": os.getenv("MINIO_BUCKET", "mlops-models"),
        "minio_dataset_bucket": os.getenv("MINIO_DATASET_BUCKET", "mlops-datasets"),
        "service_token": os.getenv("INTERNAL_SERVICE_TOKEN", ""),
    }


def _load_dataset(version_id: str, token: str, settings: dict) -> tuple[pd.DataFrame, str]:
    """从 data-service 获取数据集并加载为 DataFrame。"""
    base = settings["data_service_url"].rstrip("/")
    headers = {"Authorization": f"Bearer {token}"}
    with httpx.Client(timeout=60.0) as client:
        ver_resp = client.get(f"{base}/api/v1/datasets/versions/{version_id}", headers=headers)
        ver_resp.raise_for_status()
        version = ver_resp.json()["data"]
        ds_resp = client.get(f"{base}/api/v1/datasets/{version['dataset_id']}", headers=headers)
        ds_resp.raise_for_status()
        dataset = ds_resp.json()["data"]

    storage_path = version["storage_path"]
    bucket, object_name = storage_path.split("/", 1)
    minio = Minio(
        settings["minio_endpoint"],
        access_key=settings["minio_access_key"],
        secret_key=settings["minio_secret_key"],
        secure=False,
    )
    response = minio.get_object(bucket, object_name)
    try:
        content = response.read()
    finally:
        response.close()
        response.release_conn()

    fmt = dataset.get("format", "csv")
    buffer = io.BytesIO(content)
    if fmt == "csv":
        df = pd.read_csv(buffer)
    elif fmt == "parquet":
        df = pd.read_parquet(buffer)
    else:
        df = pd.read_json(buffer)
    return df, fmt


def _upload_model(local_path: str, job_id: str, settings: dict) -> str:
    """上传模型到 MinIO。"""
    bucket = settings["minio_bucket"]
    object_name = f"training/{job_id}/model.joblib"
    minio = Minio(
        settings["minio_endpoint"],
        access_key=settings["minio_access_key"],
        secret_key=settings["minio_secret_key"],
        secure=False,
    )
    if not minio.bucket_exists(bucket):
        minio.make_bucket(bucket)
    minio.fput_object(bucket, object_name, local_path)
    return f"{bucket}/{object_name}"


@celery_app.task(bind=True, name="training.run_job", max_retries=2)
def run_training_job(self, job_id: str, config_json: str) -> dict:
    """执行训练任务（Celery Worker 入口）。"""
    config = json.loads(config_json)
    settings = _settings()
    publisher = MetricsPublisher(settings["redis_url"])
    session_factory = get_sync_session_factory()

    algorithm_name = config["algorithm_name"]
    hyperparameters = config.get("hyperparameters", {})
    target_column = config["target_column"]
    feature_columns = config.get("feature_columns")
    token = config["token"]
    total_epochs = hyperparameters.get("epochs", 1) if algorithm_name == "mlp_classifier" else 1

    try:
        update_job_status(session_factory(), job_id, "running", progress=5.0)
        publisher.publish_status(job_id, "running", "训练任务已开始")
        publisher.publish_log(job_id, f"正在加载数据集版本 {config['dataset_version_id']}")

        df, _ = _load_dataset(config["dataset_version_id"], token, settings)
        publisher.publish_log(job_id, f"数据集加载完成，共 {len(df)} 行")

        algo = get_algorithm(algorithm_name, hyperparameters)
        ctx = TrainContext(
            target_column=target_column,
            feature_columns=feature_columns,
        )

        def on_metric(name: str, value: float, epoch: int | None) -> None:
            publisher.publish(job_id, name, value, epoch=epoch)
            save_metric(session_factory(), job_id, name, value, epoch=epoch)
            progress = min(95.0, 10.0 + (epoch or 1) / max(total_epochs, 1) * 80.0)
            update_job_status(
                session_factory(), job_id, "running",
                progress=progress, current_epoch=epoch or 0,
            )

        publisher.publish_log(job_id, f"开始训练算法: {algorithm_name}")

        resume_path = config.get("resume_checkpoint_path")
        if resume_path:
            publisher.publish_log(job_id, f"从检查点恢复训练: {resume_path}")
            bucket, object_name = resume_path.split("/", 1)
            minio = Minio(
                settings["minio_endpoint"],
                access_key=settings["minio_access_key"],
                secret_key=settings["minio_secret_key"],
                secure=False,
            )
            with tempfile.NamedTemporaryFile(suffix=".joblib", delete=False) as tmp:
                minio.fget_object(bucket, object_name, tmp.name)
                algo.load(tmp.name)
            os.unlink(tmp.name)

        final_metrics = algo.fit(df, ctx, on_metric=on_metric)

        with tempfile.NamedTemporaryFile(suffix=".joblib", delete=False) as tmp:
            algo.save(tmp.name)
            model_path = _upload_model(tmp.name, job_id, settings)
        os.unlink(tmp.name)

        save_checkpoint(session_factory(), job_id, total_epochs, model_path, final_metrics, is_best=True)
        update_job_status(
            session_factory(), job_id, "completed",
            progress=100.0, output_model_path=model_path, final_metrics=final_metrics,
        )
        publisher.publish_status(job_id, "completed", "训练完成")
        publisher.publish_log(job_id, f"训练完成，指标: {final_metrics}")
        return {"status": "completed", "metrics": final_metrics, "model_path": model_path}

    except Exception as exc:
        update_job_status(session_factory(), job_id, "failed", error_message=str(exc))
        publisher.publish_status(job_id, "failed", str(exc))
        publisher.publish_log(job_id, f"训练失败: {exc}")
        raise
