"""算法统一抽象基类。"""

from abc import ABC, abstractmethod
from typing import Any, Callable

import pandas as pd
from pydantic import BaseModel


class TrainContext(BaseModel):
    """训练上下文。"""

    target_column: str
    feature_columns: list[str] | None = None
    test_size: float = 0.2
    random_state: int = 42


class MetricCallback(BaseModel):
    """指标回调函数类型占位（运行时为 Callable）。"""

    class Config:
        arbitrary_types_allowed = True


class BaseAlgorithm(ABC):
    """所有算法的统一接口，兼容 sklearn 与 PyTorch Lightning 风格。"""

    name: str = ""
    display_name: str = ""
    category: str = ""  # classic | cnn | rnn | transformer | autoencoder
    framework: str = ""  # sklearn | xgboost | lightgbm | pytorch
    description: str = ""
    params_model: type[BaseModel] | None = None

    def __init__(self, params: dict[str, Any] | None = None) -> None:
        self.params = params or {}
        self._model: Any = None
        self._feature_columns: list[str] = []

    @abstractmethod
    def fit(
        self,
        df: pd.DataFrame,
        ctx: TrainContext,
        on_metric: Callable[[str, float, int | None], None] | None = None,
    ) -> dict[str, float]:
        """训练模型，返回最终评估指标。"""

    @abstractmethod
    def predict(self, df: pd.DataFrame) -> Any:
        """推理预测。"""

    @abstractmethod
    def evaluate(self, df: pd.DataFrame, ctx: TrainContext) -> dict[str, float]:
        """评估模型。"""

    def save(self, path: str) -> None:
        """持久化模型。"""
        import joblib

        joblib.dump({"model": self._model, "features": self._feature_columns, "params": self.params}, path)

    def load(self, path: str) -> None:
        """加载模型。"""
        import joblib

        data = joblib.load(path)
        self._model = data["model"]
        self._feature_columns = data.get("features", [])
        self.params = data.get("params", {})

    def _prepare_xy(
        self, df: pd.DataFrame, ctx: TrainContext
    ) -> tuple[pd.DataFrame, pd.Series, list[str]]:
        """准备特征矩阵与标签。"""
        if ctx.target_column not in df.columns:
            raise ValueError(f"目标列不存在: {ctx.target_column}")
        feature_cols = ctx.feature_columns or [
            c for c in df.columns if c != ctx.target_column and pd.api.types.is_numeric_dtype(df[c])
        ]
        if not feature_cols:
            raise ValueError("未找到可用的数值特征列")
        x = df[feature_cols].copy()
        y = df[ctx.target_column]
        self._feature_columns = feature_cols
        return x, y, feature_cols

    def get_parameter_schema(self) -> dict[str, Any]:
        """返回参数 JSON Schema，供前端表单渲染。"""
        if self.params_model:
            return self.params_model.model_json_schema()
        return {"type": "object", "properties": {}}
