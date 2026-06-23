"""HTTP client for data-service."""

import uuid
from typing import Any

import httpx

from feature_service.core.config import FeatureSettings
from platform_common.exceptions.base import NotFoundError, ValidationError


class DataServiceClient:
    """Fetch dataset version metadata from data-service."""

    def __init__(self, settings: FeatureSettings) -> None:
        self._base_url = settings.data_service_url.rstrip("/")

    async def get_version(self, version_id: uuid.UUID, token: str) -> dict[str, Any]:
        """Get dataset version metadata."""
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get(
                f"{self._base_url}/api/v1/datasets/versions/{version_id}",
                headers={"Authorization": f"Bearer {token}"},
            )
        if resp.status_code == 404:
            raise NotFoundError(message="Dataset version not found")
        if resp.status_code != 200:
            raise ValidationError(message=f"Failed to fetch dataset version: {resp.text}")
        body = resp.json()
        if body.get("code") != 0:
            raise ValidationError(message=body.get("message", "data-service error"))
        return body["data"]

    async def get_dataset(self, dataset_id: uuid.UUID, token: str) -> dict[str, Any]:
        """Get dataset metadata including format."""
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get(
                f"{self._base_url}/api/v1/datasets/{dataset_id}",
                headers={"Authorization": f"Bearer {token}"},
            )
        if resp.status_code != 200:
            raise ValidationError(message="Failed to fetch dataset")
        body = resp.json()
        return body["data"]
