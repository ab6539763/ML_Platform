"""Dataset file parsing utilities."""

import hashlib
import json
from io import BytesIO
from typing import Any

import pandas as pd


def compute_checksum(data: bytes) -> str:
    """Compute SHA-256 checksum."""
    return hashlib.sha256(data).hexdigest()


def detect_format(filename: str, declared: str) -> str:
    """Detect or validate file format from extension."""
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    mapping = {"csv": "csv", "parquet": "parquet", "pq": "parquet", "json": "json", "jsonl": "json"}
    detected = mapping.get(ext, declared)
    if declared in {"csv", "parquet", "json"} and detected != declared:
        return declared
    return detected


def load_dataframe(data: bytes, fmt: str) -> pd.DataFrame:
    """Load bytes into a pandas DataFrame."""
    buffer = BytesIO(data)
    if fmt == "csv":
        return pd.read_csv(buffer)
    if fmt == "parquet":
        return pd.read_parquet(buffer)
    if fmt == "json":
        try:
            return pd.read_json(buffer)
        except ValueError:
            buffer.seek(0)
            records = [json.loads(line) for line in buffer.read().decode("utf-8").splitlines() if line.strip()]
            return pd.DataFrame(records)
    raise ValueError(f"Unsupported format: {fmt}")


def schema_from_dataframe(df: pd.DataFrame) -> dict[str, Any]:
    """Extract column schema from DataFrame."""
    columns = []
    for col in df.columns:
        dtype = str(df[col].dtype)
        columns.append({"name": str(col), "dtype": dtype, "nullable": bool(df[col].isnull().any())})
    return {"columns": columns}


def content_type_for_format(fmt: str) -> str:
    """Map format to MIME type."""
    return {
        "csv": "text/csv",
        "parquet": "application/octet-stream",
        "json": "application/json",
    }.get(fmt, "application/octet-stream")
