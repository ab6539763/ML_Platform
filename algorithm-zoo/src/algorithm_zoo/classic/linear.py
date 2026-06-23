"""经典机器学习 - 线性模型。"""

from typing import Any, Callable

import pandas as pd
from pydantic import BaseModel, Field
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import accuracy_score, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split

from algorithm_zoo.base import BaseAlgorithm, TrainContext
from algorithm_zoo.registry import register_algorithm


class LogisticRegressionParams(BaseModel):
    """逻辑回归超参数。"""

    C: float = Field(default=1.0, ge=0.01, le=100.0, description="正则化强度")
    max_iter: int = Field(default=200, ge=50, le=2000, description="最大迭代次数")


@register_algorithm(
    name="logistic_regression",
    display_name="逻辑回归",
    category="classic",
    framework="sklearn",
    description="适用于二分类/多分类的线性分类器",
)
class LogisticRegressionAlgo(BaseAlgorithm):
    """逻辑回归分类器。"""

    params_model = LogisticRegressionParams

    def fit(
        self,
        df: pd.DataFrame,
        ctx: TrainContext,
        on_metric: Callable[[str, float, int | None], None] | None = None,
    ) -> dict[str, float]:
        x, y, _ = self._prepare_xy(df, ctx)
        params = LogisticRegressionParams(**self.params)
        x_train, x_test, y_train, y_test = train_test_split(
            x, y, test_size=ctx.test_size, random_state=ctx.random_state
        )
        self._model = LogisticRegression(C=params.C, max_iter=params.max_iter)
        self._model.fit(x_train, y_train)
        pred = self._model.predict(x_test)
        acc = float(accuracy_score(y_test, pred))
        if on_metric:
            on_metric("val_accuracy", acc, 1)
        return {"val_accuracy": acc}

    def predict(self, df: pd.DataFrame) -> Any:
        return self._model.predict(df[self._feature_columns])

    def evaluate(self, df: pd.DataFrame, ctx: TrainContext) -> dict[str, float]:
        x, y, _ = self._prepare_xy(df, ctx)
        pred = self._model.predict(x)
        return {"accuracy": float(accuracy_score(y, pred))}


class RidgeParams(BaseModel):
    """岭回归超参数。"""

    alpha: float = Field(default=1.0, ge=0.01, le=100.0, description="正则化系数")


@register_algorithm(
    name="ridge_regression",
    display_name="岭回归",
    category="classic",
    framework="sklearn",
    description="适用于回归任务的线性模型",
)
class RidgeRegressionAlgo(BaseAlgorithm):
    """岭回归。"""

    params_model = RidgeParams

    def fit(
        self,
        df: pd.DataFrame,
        ctx: TrainContext,
        on_metric: Callable[[str, float, int | None], None] | None = None,
    ) -> dict[str, float]:
        x, y, _ = self._prepare_xy(df, ctx)
        params = RidgeParams(**self.params)
        x_train, x_test, y_train, y_test = train_test_split(
            x, y, test_size=ctx.test_size, random_state=ctx.random_state
        )
        self._model = Ridge(alpha=params.alpha)
        self._model.fit(x_train, y_train)
        pred = self._model.predict(x_test)
        mse = float(mean_squared_error(y_test, pred))
        r2 = float(r2_score(y_test, pred))
        if on_metric:
            on_metric("val_mse", mse, 1)
            on_metric("val_r2", r2, 1)
        return {"val_mse": mse, "val_r2": r2}

    def predict(self, df: pd.DataFrame) -> Any:
        return self._model.predict(df[self._feature_columns])

    def evaluate(self, df: pd.DataFrame, ctx: TrainContext) -> dict[str, float]:
        x, y, _ = self._prepare_xy(df, ctx)
        pred = self._model.predict(x)
        return {
            "mse": float(mean_squared_error(y, pred)),
            "r2": float(r2_score(y, pred)),
        }
