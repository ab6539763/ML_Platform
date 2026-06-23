"""Dataset statistics computation."""

from typing import Any

import numpy as np
import pandas as pd


def _safe_float(value: Any) -> float | None:
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return None
    return float(value)


def compute_column_stats(df: pd.DataFrame) -> dict[str, Any]:
    """Compute per-column statistics."""
    stats: dict[str, Any] = {}
    for col in df.columns:
        series = df[col]
        col_stats: dict[str, Any] = {
            "dtype": str(series.dtype),
            "null_count": int(series.isnull().sum()),
            "null_ratio": round(float(series.isnull().mean()), 4),
            "unique_count": int(series.nunique(dropna=True)),
        }
        if pd.api.types.is_numeric_dtype(series):
            col_stats.update(
                {
                    "min": _safe_float(series.min()),
                    "max": _safe_float(series.max()),
                    "mean": _safe_float(series.mean()),
                    "std": _safe_float(series.std()),
                    "median": _safe_float(series.median()),
                }
            )
            # histogram for numeric
            counts, bins = np.histogram(series.dropna(), bins=min(10, max(series.nunique(), 1)))
            col_stats["distribution"] = {
                "bins": [round(float(b), 4) for b in bins.tolist()],
                "counts": [int(c) for c in counts.tolist()],
            }
        else:
            top_values = series.value_counts(dropna=True).head(5)
            col_stats["top_values"] = {str(k): int(v) for k, v in top_values.items()}
        stats[str(col)] = col_stats
    return stats


def compute_correlation_matrix(df: pd.DataFrame) -> dict[str, Any] | None:
    """Compute correlation matrix for numeric columns."""
    numeric_df = df.select_dtypes(include=[np.number])
    if numeric_df.shape[1] < 2:
        return None
    corr = numeric_df.corr().round(4)
    return {
        "columns": [str(c) for c in corr.columns],
        "matrix": corr.values.tolist(),
    }


def compute_summary(df: pd.DataFrame) -> dict[str, Any]:
    """Compute dataset-level summary."""
    return {
        "row_count": int(len(df)),
        "column_count": int(len(df.columns)),
        "memory_bytes": int(df.memory_usage(deep=True).sum()),
        "duplicate_rows": int(df.duplicated().sum()),
        "numeric_columns": int(df.select_dtypes(include=[np.number]).shape[1]),
        "categorical_columns": int(df.select_dtypes(include=["object", "category"]).shape[1]),
    }
