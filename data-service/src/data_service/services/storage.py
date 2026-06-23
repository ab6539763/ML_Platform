"""MinIO object storage client."""

import io
from functools import lru_cache

from minio import Minio
from minio.error import S3Error

from data_service.core.config import DataSettings, get_settings


class StorageClient:
    """Wrapper around MinIO for dataset file operations."""

    def __init__(self, settings: DataSettings) -> None:
        self._settings = settings
        self._client = Minio(
            settings.minio_endpoint,
            access_key=settings.minio_access_key,
            secret_key=settings.minio_secret_key,
            secure=settings.minio_secure,
        )
        self._ensure_bucket()

    def _ensure_bucket(self) -> None:
        """Create bucket if it does not exist."""
        bucket = self._settings.minio_bucket
        if not self._client.bucket_exists(bucket):
            self._client.make_bucket(bucket)

    def upload_bytes(self, object_name: str, data: bytes, content_type: str) -> str:
        """Upload bytes and return object path."""
        bucket = self._settings.minio_bucket
        self._client.put_object(
            bucket,
            object_name,
            io.BytesIO(data),
            length=len(data),
            content_type=content_type,
        )
        return f"{bucket}/{object_name}"

    def download_bytes(self, object_name: str) -> bytes:
        """Download object as bytes."""
        bucket = self._settings.minio_bucket
        response = self._client.get_object(bucket, object_name)
        try:
            return response.read()
        finally:
            response.close()
            response.release_conn()

    def delete_object(self, object_name: str) -> None:
        """Delete object from bucket."""
        try:
            self._client.remove_object(self._settings.minio_bucket, object_name)
        except S3Error:
            pass


@lru_cache
def get_storage_client() -> StorageClient:
    """Return cached storage client."""
    return StorageClient(get_settings())
