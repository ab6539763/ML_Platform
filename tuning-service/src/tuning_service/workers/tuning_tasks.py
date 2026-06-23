"""Celery 异步调优任务。"""

import io
import json
import os

import httpx
import optuna
import pandas as pd
from minio import Minio

from algorithm_zoo import get_algorithm
from algorithm_zoo.base import TrainContext
from tuning_service.services.optuna_runner import build_pruner, build_sampler, suggest_params
from tuning_service.services.sync_db import get_study_config, get_sync_session_factory, save_trial, update_study_status
from tuning_service.workers.celery_app import celery_app


def _settings() -> dict:
    return {
        "data_service_url": os.getenv("DATA_SERVICE_URL", "http://localhost:8001"),
        "experiment_service_url": os.getenv("EXPERIMENT_SERVICE_URL", "http://localhost:8005"),
        "minio_endpoint": os.getenv("MINIO_ENDPOINT", "localhost:9000"),
        "minio_access_key": os.getenv("MINIO_ACCESS_KEY", "minioadmin"),
        "minio_secret_key": os.getenv("MINIO_SECRET_KEY", "minioadmin"),
        "minio_dataset_bucket": os.getenv("MINIO_DATASET_BUCKET", "mlops-datasets"),
    }


def _load_dataset(version_id: str, token: str, settings: dict) -> pd.DataFrame:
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
        return pd.read_csv(buffer)
    if fmt == "parquet":
        return pd.read_parquet(buffer)
    return pd.read_json(buffer)


def _log_experiment_run(
    settings: dict,
    token: str,
    experiment_id: str | None,
    run_name: str,
    params: dict,
    metrics: dict,
) -> None:
    if not experiment_id:
        return
    base = settings["experiment_service_url"].rstrip("/")
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    with httpx.Client(timeout=30.0) as client:
        run_resp = client.post(
            f"{base}/api/v1/experiments/{experiment_id}/runs",
            headers=headers,
            json={"name": run_name, "params": params, "tags": {"source": "tuning"}},
        )
        if run_resp.status_code != 200:
            return
        run_id = run_resp.json()["data"]["id"]
        for key, value in metrics.items():
            client.post(
                f"{base}/api/v1/experiments/runs/{run_id}/metrics",
                headers=headers,
                json={"key": key, "value": float(value), "step": 0},
            )
        client.post(
            f"{base}/api/v1/experiments/runs/{run_id}/finish",
            headers=headers,
            json={"status": "finished"},
        )


@celery_app.task(bind=True, name="tuning.run_study", max_retries=1)
def run_tuning_study(self, study_id: str, config_json: str) -> dict:
    """执行超参调优研究。"""
    config = json.loads(config_json)
    settings = _settings()
    session_factory = get_sync_session_factory()
    session = session_factory()

    study_row = get_study_config(session, study_id)
    if study_row is None:
        raise ValueError(f"调优研究不存在: {study_id}")

    token = config["token"]
    search_space = study_row.search_space
    direction = study_row.direction
    objective_metric = study_row.objective_metric

    try:
        update_study_status(session, study_id, "running")
        df = _load_dataset(str(study_row.dataset_version_id), token, settings)

        sampler = build_sampler(study_row.sampler, search_space)
        pruner = build_pruner(study_row.pruner)
        optuna_study = optuna.create_study(
            direction=direction,
            sampler=sampler,
            pruner=pruner,
            study_name=f"mlops-{study_id[:8]}",
        )

        best_trial_id: str | None = None

        def objective(trial: optuna.Trial) -> float:
            nonlocal best_trial_id
            suggested = suggest_params(trial, search_space)
            hyperparameters = {**study_row.base_hyperparameters, **suggested}
            trial_db_id = save_trial(
                session_factory(),
                study_id,
                trial.number,
                suggested,
                state="running",
            )

            algo = get_algorithm(study_row.algorithm_name, hyperparameters)
            ctx = TrainContext(target_column=study_row.target_column)
            metrics = algo.fit(df, ctx)
            value = float(metrics.get(objective_metric, 0.0))

            save_trial(
                session_factory(),
                study_id,
                trial.number,
                suggested,
                value=value,
                state="complete",
                trial_id=trial_db_id,
            )
            _log_experiment_run(
                settings,
                token,
                str(study_row.experiment_id) if study_row.experiment_id else None,
                f"trial-{trial.number}",
                hyperparameters,
                metrics,
            )
            return value

        optuna_study.optimize(objective, n_trials=study_row.n_trials, n_jobs=study_row.n_parallel)

        if optuna_study.best_trial:
            best = optuna_study.best_trial
            from sqlalchemy import select

            from tuning_service.models import TuningTrial

            result = session.execute(
                select(TuningTrial).where(
                    TuningTrial.study_id == study_row.id,
                    TuningTrial.trial_number == best.number,
                )
            )
            db_trial = result.scalar_one_or_none()
            if db_trial:
                best_trial_id = str(db_trial.id)

        update_study_status(
            session_factory(),
            study_id,
            "completed",
            best_trial_id=best_trial_id,
            best_value=optuna_study.best_value,
        )
        return {
            "status": "completed",
            "best_value": optuna_study.best_value,
            "best_params": optuna_study.best_params,
        }
    except Exception as exc:
        update_study_status(session_factory(), study_id, "failed", error_message=str(exc))
        raise
