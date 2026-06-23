"""Build sklearn pipelines from step definitions."""

from typing import Any

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import MinMaxScaler, OneHotEncoder, StandardScaler
from sklearn.feature_selection import VarianceThreshold


class DropColumnsTransformer:
    """Drop specified columns."""

    def __init__(self, columns: list[str]) -> None:
        self.columns = columns

    def fit(self, X: pd.DataFrame, y=None):
        return self

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        cols = [c for c in self.columns if c in X.columns]
        return X.drop(columns=cols, errors="ignore")


class LabelEncodeTransformer:
    """Label-encode object columns."""

    def __init__(self, columns: list[str]) -> None:
        self.columns = columns
        self._maps: dict[str, dict[Any, int]] = {}

    def fit(self, X: pd.DataFrame, y=None):
        for col in self.columns:
            if col in X.columns:
                unique = X[col].astype(str).unique()
                self._maps[col] = {v: i for i, v in enumerate(sorted(unique))}
        return self

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        result = X.copy()
        for col, mapping in self._maps.items():
            if col in result.columns:
                result[col] = result[col].astype(str).map(mapping).fillna(-1).astype(int)
        return result


def build_sklearn_pipeline(steps: list[dict[str, Any]]) -> Pipeline:
    """Build a sklearn Pipeline from step definitions."""
    transformers: list[tuple[str, Any, list[str]]] = []
    drop_cols: list[str] = []
    remainder = "passthrough"
    pipeline_steps: list[tuple[str, Any]] = []

    for step in steps:
        step_type = step["type"]
        params = step.get("params", {})
        columns = params.get("columns", [])

        if step_type == "drop_columns":
            drop_cols.extend(columns)
            continue

        if step_type == "fill_missing":
            strategy = params.get("strategy", "mean")
            fill_value = params.get("fill_value")
            imputer = SimpleImputer(strategy=strategy, fill_value=fill_value)
            pipeline_steps.append((step["name"], imputer))
            continue

        if step_type == "standard_scale":
            transformers.append((step["name"], StandardScaler(), columns))
        elif step_type == "min_max_scale":
            transformers.append((step["name"], MinMaxScaler(), columns))
        elif step_type == "one_hot_encode":
            transformers.append(
                (step["name"], OneHotEncoder(handle_unknown="ignore", sparse_output=False), columns)
            )
        elif step_type == "label_encode":
            pipeline_steps.append((step["name"], LabelEncodeTransformer(columns)))
        elif step_type == "variance_threshold":
            threshold = params.get("threshold", 0.0)
            pipeline_steps.append((step["name"], VarianceThreshold(threshold=threshold)))

    if transformers:
        ct = ColumnTransformer(transformers=transformers, remainder=remainder)
        pipeline_steps.insert(0, ("column_transformer", ct))

    if drop_cols:
        pipeline_steps.insert(0, ("drop_columns", DropColumnsTransformer(drop_cols)))

    if not pipeline_steps:
        pipeline_steps.append(("identity", "passthrough"))

    return Pipeline(pipeline_steps)


def pipeline_to_dataframe(
    result: Any,
    original_columns: list[str] | None = None,
    feature_names: list[str] | None = None,
) -> pd.DataFrame:
    """Convert pipeline output to DataFrame with string column names."""
    import numpy as np

    if isinstance(result, pd.DataFrame):
        return result
    if hasattr(result, "toarray"):
        result = result.toarray()
    arr = np.asarray(result)
    if arr.ndim == 1:
        arr = arr.reshape(-1, 1)
    n_cols = arr.shape[1]
    if feature_names is not None and len(feature_names) == n_cols:
        cols = [str(c) for c in feature_names]
    else:
        cols = [f"feature_{i}" for i in range(n_cols)]
    return pd.DataFrame(arr, columns=cols)


def get_feature_names(pipeline: Pipeline) -> list[str] | None:
    """Extract output feature names from fitted pipeline."""
    ct = pipeline.named_steps.get("column_transformer")
    if ct is not None and hasattr(ct, "get_feature_names_out"):
        return [str(n) for n in ct.get_feature_names_out()]
    return None
