"""MLflow 同步工具（轻量集成）。"""

from __future__ import annotations

import os
from typing import Any

import mlflow


def _ensure_tracking_uri(uri: str) -> None:
    os.makedirs(uri.replace("file://", ""), exist_ok=True)
    mlflow.set_tracking_uri(uri)


def create_mlflow_experiment(name: str, tracking_uri: str) -> str:
    """在 MLflow 中创建实验，返回 experiment_id。"""
    _ensure_tracking_uri(tracking_uri)
    try:
        return str(mlflow.create_experiment(name))
    except Exception:
        exp = mlflow.get_experiment_by_name(name)
        if exp:
            return exp.experiment_id
        raise


def start_mlflow_run(
    experiment_id: str,
    tracking_uri: str,
    run_name: str | None = None,
    tags: dict[str, Any] | None = None,
) -> tuple[str, str]:
    """启动 MLflow Run，返回 (run_id, artifact_uri)。"""
    _ensure_tracking_uri(tracking_uri)
    mlflow.set_experiment(experiment_id=experiment_id)
    run = mlflow.start_run(run_name=run_name, tags=tags or {})
    return run.info.run_id, run.info.artifact_uri or ""


def log_mlflow_params(params: dict[str, Any]) -> None:
    """记录 MLflow 参数。"""
    for key, value in params.items():
        mlflow.log_param(key, value)


def log_mlflow_metric(key: str, value: float, step: int = 0) -> None:
    """记录 MLflow 指标。"""
    mlflow.log_metric(key, value, step=step)


def end_mlflow_run(status: str = "FINISHED") -> None:
    """结束当前 MLflow Run。"""
    mlflow.end_run(status=status)
