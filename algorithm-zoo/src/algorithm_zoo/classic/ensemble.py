"""经典机器学习 - 集成学习。"""

from typing import Any, Callable

import pandas as pd
from pydantic import BaseModel, Field
from sklearn.metrics import accuracy_score, mean_squared_error
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder

from algorithm_zoo.base import BaseAlgorithm, TrainContext
from algorithm_zoo.registry import register_algorithm


class XGBoostParams(BaseModel):
    """XGBoost 超参数。"""

    n_estimators: int = Field(default=100, ge=10, le=500, description="迭代轮数")
    max_depth: int = Field(default=6, ge=1, le=20, description="树深度")
    learning_rate: float = Field(default=0.1, ge=0.01, le=1.0, description="学习率")


class LightGBMParams(BaseModel):
    """LightGBM 超参数。"""

    n_estimators: int = Field(default=100, ge=10, le=500, description="迭代轮数")
    max_depth: int = Field(default=-1, description="树深度，-1 表示不限制")
    learning_rate: float = Field(default=0.1, ge=0.01, le=1.0, description="学习率")


@register_algorithm(
    name="xgboost_classifier",
    display_name="XGBoost 分类器",
    category="classic",
    framework="xgboost",
    description="梯度提升树分类器，表格数据表现优异",
)
class XGBoostClassifierAlgo(BaseAlgorithm):
    """XGBoost 分类。"""

    params_model = XGBoostParams

    def fit(
        self,
        df: pd.DataFrame,
        ctx: TrainContext,
        on_metric: Callable[[str, float, int | None], None] | None = None,
    ) -> dict[str, float]:
        import xgboost as xgb

        x, y, _ = self._prepare_xy(df, ctx)
        params = XGBoostParams(**self.params)
        le = LabelEncoder()
        y_enc = le.fit_transform(y)
        self._label_encoder = le
        x_train, x_test, y_train, y_test = train_test_split(
            x, y_enc, test_size=ctx.test_size, random_state=ctx.random_state
        )
        self._model = xgb.XGBClassifier(
            n_estimators=params.n_estimators,
            max_depth=params.max_depth,
            learning_rate=params.learning_rate,
            random_state=ctx.random_state,
            verbosity=0,
        )
        self._model.fit(x_train, y_train, eval_set=[(x_test, y_test)], verbose=False)
        pred = self._model.predict(x_test)
        acc = float(accuracy_score(y_test, pred))
        if on_metric:
            on_metric("val_accuracy", acc, 1)
        return {"val_accuracy": acc}

    def predict(self, df: pd.DataFrame) -> Any:
        pred = self._model.predict(df[self._feature_columns])
        return self._label_encoder.inverse_transform(pred)

    def evaluate(self, df: pd.DataFrame, ctx: TrainContext) -> dict[str, float]:
        x, y, _ = self._prepare_xy(df, ctx)
        y_enc = self._label_encoder.transform(y)
        return {"accuracy": float(accuracy_score(y_enc, self._model.predict(x)))}


@register_algorithm(
    name="lightgbm_regressor",
    display_name="LightGBM 回归器",
    category="classic",
    framework="lightgbm",
    description="轻量级梯度提升回归器，训练速度快",
)
class LightGBMRegressorAlgo(BaseAlgorithm):
    """LightGBM 回归。"""

    params_model = LightGBMParams

    def fit(
        self,
        df: pd.DataFrame,
        ctx: TrainContext,
        on_metric: Callable[[str, float, int | None], None] | None = None,
    ) -> dict[str, float]:
        import lightgbm as lgb

        x, y, _ = self._prepare_xy(df, ctx)
        params = LightGBMParams(**self.params)
        x_train, x_test, y_train, y_test = train_test_split(
            x, y, test_size=ctx.test_size, random_state=ctx.random_state
        )
        self._model = lgb.LGBMRegressor(
            n_estimators=params.n_estimators,
            max_depth=params.max_depth,
            learning_rate=params.learning_rate,
            random_state=ctx.random_state,
            verbose=-1,
        )
        self._model.fit(x_train, y_train, eval_set=[(x_test, y_test)])
        pred = self._model.predict(x_test)
        mse = float(mean_squared_error(y_test, pred))
        if on_metric:
            on_metric("val_mse", mse, 1)
        return {"val_mse": mse}

    def predict(self, df: pd.DataFrame) -> Any:
        return self._model.predict(df[self._feature_columns])

    def evaluate(self, df: pd.DataFrame, ctx: TrainContext) -> dict[str, float]:
        x, y, _ = self._prepare_xy(df, ctx)
        return {"mse": float(mean_squared_error(y, self._model.predict(x)))}
