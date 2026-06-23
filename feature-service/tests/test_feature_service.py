"""Feature service tests."""

import uuid
from unittest.mock import AsyncMock, patch

import pytest
from feature_service.pipelines.builder import build_sklearn_pipeline
from feature_service.services.parser import load_dataframe
import pandas as pd


SAMPLE_CSV = b"age,income,city\n30,50000,Beijing\n25,60000,Shanghai\n40,70000,Beijing\n"


def test_build_pipeline():
    steps = [
        {"name": "fill", "type": "fill_missing", "params": {"strategy": "mean"}},
        {"name": "scale", "type": "standard_scale", "params": {"columns": ["age", "income"]}},
        {"name": "encode", "type": "one_hot_encode", "params": {"columns": ["city"]}},
    ]
    pipeline = build_sklearn_pipeline(steps)
    df = load_dataframe(SAMPLE_CSV, "csv")
    result = pipeline.fit_transform(df)
    assert result is not None


def test_label_encode_pipeline():
    steps = [
        {"name": "encode", "type": "label_encode", "params": {"columns": ["city"]}},
    ]
    pipeline = build_sklearn_pipeline(steps)
    df = load_dataframe(SAMPLE_CSV, "csv")
    out = pipeline.fit_transform(df)
    assert isinstance(out, pd.DataFrame)
