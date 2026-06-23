"""Dataset file parsing for feature service."""

import json
from io import BytesIO

import pandas as pd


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
