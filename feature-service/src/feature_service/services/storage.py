"""MinIO storage for feature pipelines."""

import io
from functools import lru_cache

import joblib
from minio import Minio

from feature_service.core.config import FeatureSettings, get_settings


class PipelineStorage:
    """Store and load fitted sklearn pipelines."""

    def __init__(self, settings: FeatureSettings) -> None:
        self._settings = settings
        self._client = Minio(
            settings.minio_endpoint,
            access_key=settings.minio_access_key,
            secret_key=settings.minio_secret_key,
            secure=settings.minio_secure,
        )
        bucket = settings.minio_pipeline_bucket
        if not self._client.bucket_exists(bucket):
            self._client.make_bucket(bucket)

    def save_pipeline(self, pipeline_id: str, pipeline: object) -> str:
        """Serialize and upload pipeline."""
        buffer = io.BytesIO()
        joblib.dump(pipeline, buffer)
        data = buffer.getvalue()
        object_name = f"pipelines/{pipeline_id}/model.joblib"
        bucket = self._settings.minio_pipeline_bucket
        self._client.put_object(
            bucket, object_name, io.BytesIO(data), length=len(data), content_type="application/octet-stream"
        )
        return f"{bucket}/{object_name}"

    def load_pipeline(self, artifact_path: str) -> object:
        """Load pipeline from MinIO."""
        bucket, object_name = artifact_path.split("/", 1)
        response = self._client.get_object(bucket, object_name)
        try:
            return joblib.load(io.BytesIO(response.read()))
        finally:
            response.close()
            response.release_conn()

    def download_dataset(self, storage_path: str) -> bytes:
        """Download dataset file from datasets bucket."""
        bucket, object_name = storage_path.split("/", 1)
        response = self._client.get_object(bucket, object_name)
        try:
            return response.read()
        finally:
            response.close()
            response.release_conn()


@lru_cache
def get_pipeline_storage() -> PipelineStorage:
    return PipelineStorage(get_settings())
