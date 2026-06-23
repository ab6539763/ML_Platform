"""经典机器学习 - 树模型。"""

from typing import Any, Callable

import pandas as pd
from pydantic import BaseModel, Field
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.metrics import accuracy_score, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split

from algorithm_zoo.base import BaseAlgorithm, TrainContext
from algorithm_zoo.registry import register_algorithm


class RandomForestParams(BaseModel):
    """随机森林超参数。"""

    n_estimators: int = Field(default=100, ge=10, le=500, description="树的数量")
    max_depth: int | None = Field(default=None, ge=1, le=50, description="最大深度")
    min_samples_split: int = Field(default=2, ge=2, le=20, description="分裂最小样本数")


@register_algorithm(
    name="random_forest_classifier",
    display_name="随机森林分类器",
    category="classic",
    framework="sklearn",
    description="集成树模型，适用于分类任务，鲁棒性强",
)
class RandomForestClassifierAlgo(BaseAlgorithm):
    """随机森林分类。"""

    params_model = RandomForestParams

    def fit(
        self,
        df: pd.DataFrame,
        ctx: TrainContext,
        on_metric: Callable[[str, float, int | None], None] | None = None,
    ) -> dict[str, float]:
        x, y, _ = self._prepare_xy(df, ctx)
        params = RandomForestParams(**self.params)
        x_train, x_test, y_train, y_test = train_test_split(
            x, y, test_size=ctx.test_size, random_state=ctx.random_state
        )
        self._model = RandomForestClassifier(
            n_estimators=params.n_estimators,
            max_depth=params.max_depth,
            min_samples_split=params.min_samples_split,
            random_state=ctx.random_state,
        )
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
        return {"accuracy": float(accuracy_score(y, self._model.predict(x)))}


@register_algorithm(
    name="random_forest_regressor",
    display_name="随机森林回归器",
    category="classic",
    framework="sklearn",
    description="集成树模型，适用于回归任务",
)
class RandomForestRegressorAlgo(BaseAlgorithm):
    """随机森林回归。"""

    params_model = RandomForestParams

    def fit(
        self,
        df: pd.DataFrame,
        ctx: TrainContext,
        on_metric: Callable[[str, float, int | None], None] | None = None,
    ) -> dict[str, float]:
        x, y, _ = self._prepare_xy(df, ctx)
        params = RandomForestParams(**self.params)
        x_train, x_test, y_train, y_test = train_test_split(
            x, y, test_size=ctx.test_size, random_state=ctx.random_state
        )
        self._model = RandomForestRegressor(
            n_estimators=params.n_estimators,
            max_depth=params.max_depth,
            random_state=ctx.random_state,
        )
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
        return {"mse": float(mean_squared_error(y, pred)), "r2": float(r2_score(y, pred))}
