"""Celery 应用配置。"""

import os

from celery import Celery

broker = os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/3")
backend = os.getenv("CELERY_RESULT_BACKEND", "redis://localhost:6379/4")

celery_app = Celery("tuning", broker=broker, backend=backend)
celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    timezone="Asia/Shanghai",
    enable_utc=True,
)
celery_app.autodiscover_tasks(["tuning_service.workers"])

import tuning_service.workers.tuning_tasks  # noqa: E402, F401
