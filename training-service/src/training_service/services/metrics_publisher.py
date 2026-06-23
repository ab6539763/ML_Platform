"""指标发布器 - Redis Pub/Sub 实时推送。"""

import json
from datetime import UTC, datetime

import redis


class MetricsPublisher:
    """将训练指标发布到 Redis，供 SSE 端点消费。"""

    def __init__(self, redis_url: str) -> None:
        self._client = redis.from_url(redis_url, decode_responses=True)

    def _channel(self, job_id: str) -> str:
        return f"training:metrics:{job_id}"

    def publish(
        self,
        job_id: str,
        metric_name: str,
        metric_value: float,
        epoch: int | None = None,
        step: int | None = None,
    ) -> None:
        payload = {
            "metric_name": metric_name,
            "metric_value": metric_value,
            "epoch": epoch,
            "step": step,
            "timestamp": datetime.now(UTC).isoformat(),
        }
        self._client.publish(self._channel(job_id), json.dumps(payload))

    def publish_status(self, job_id: str, status: str, message: str = "") -> None:
        payload = {"type": "status", "status": status, "message": message}
        self._client.publish(self._channel(job_id), json.dumps(payload))

    def publish_log(self, job_id: str, message: str) -> None:
        payload = {"type": "log", "message": message}
        self._client.publish(self._channel(job_id), json.dumps(payload))
