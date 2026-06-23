"""深度学习 - 多层感知机（表格数据）。"""

from typing import Any, Callable

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from pydantic import BaseModel, Field
from sklearn.metrics import accuracy_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder, StandardScaler
from torch.utils.data import DataLoader, TensorDataset

from algorithm_zoo.base import BaseAlgorithm, TrainContext
from algorithm_zoo.registry import register_algorithm


class MLPParams(BaseModel):
    """MLP 超参数。"""

    hidden_size: int = Field(default=64, ge=16, le=512, description="隐藏层大小")
    num_layers: int = Field(default=2, ge=1, le=5, description="隐藏层数量")
    learning_rate: float = Field(default=0.001, ge=0.0001, le=0.1, description="学习率")
    epochs: int = Field(default=10, ge=1, le=100, description="训练轮数")
    batch_size: int = Field(default=32, ge=8, le=256, description="批大小")


class _MLPNet(nn.Module):
    def __init__(self, input_dim: int, hidden: int, layers: int, output_dim: int):
        super().__init__()
        modules: list[nn.Module] = []
        dim = input_dim
        for _ in range(layers):
            modules.extend([nn.Linear(dim, hidden), nn.ReLU(), nn.Dropout(0.1)])
            dim = hidden
        modules.append(nn.Linear(dim, output_dim))
        self.net = nn.Sequential(*modules)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x)


@register_algorithm(
    name="mlp_classifier",
    display_name="MLP 分类器",
    category="autoencoder",
    framework="pytorch",
    description="基于 PyTorch 的多层感知机，适用于表格数据分类",
)
class MLPClassifierAlgo(BaseAlgorithm):
    """PyTorch MLP 分类器（轻量 Lightning 风格训练循环）。"""

    params_model = MLPParams

    def fit(
        self,
        df: pd.DataFrame,
        ctx: TrainContext,
        on_metric: Callable[[str, float, int | None], None] | None = None,
    ) -> dict[str, float]:
        params = MLPParams(**self.params)
        x, y, _ = self._prepare_xy(df, ctx)
        le = LabelEncoder()
        y_enc = le.fit_transform(y)
        self._label_encoder = le
        self._scaler = StandardScaler()
        x_scaled = self._scaler.fit_transform(x)
        x_train, x_test, y_train, y_test = train_test_split(
            x_scaled, y_enc, test_size=ctx.test_size, random_state=ctx.random_state
        )
        input_dim = x_train.shape[1]
        output_dim = len(le.classes_)
        self._model = _MLPNet(input_dim, params.hidden_size, params.num_layers, output_dim)
        optimizer = torch.optim.Adam(self._model.parameters(), lr=params.learning_rate)
        criterion = nn.CrossEntropyLoss()

        train_ds = TensorDataset(
            torch.tensor(x_train, dtype=torch.float32),
            torch.tensor(y_train, dtype=torch.long),
        )
        loader = DataLoader(train_ds, batch_size=params.batch_size, shuffle=True)

        for epoch in range(1, params.epochs + 1):
            self._model.train()
            for xb, yb in loader:
                optimizer.zero_grad()
                loss = criterion(self._model(xb), yb)
                loss.backward()
                optimizer.step()

            self._model.eval()
            with torch.no_grad():
                logits = self._model(torch.tensor(x_test, dtype=torch.float32))
                pred = logits.argmax(dim=1).numpy()
            acc = float(accuracy_score(y_test, pred))
            if on_metric:
                on_metric("val_accuracy", acc, epoch)
                on_metric("train_loss", float(loss.item()), epoch)

        return {"val_accuracy": acc}

    def predict(self, df: pd.DataFrame) -> Any:
        x = self._scaler.transform(df[self._feature_columns])
        self._model.eval()
        with torch.no_grad():
            logits = self._model(torch.tensor(x, dtype=torch.float32))
            pred = logits.argmax(dim=1).numpy()
        return self._label_encoder.inverse_transform(pred)

    def evaluate(self, df: pd.DataFrame, ctx: TrainContext) -> dict[str, float]:
        x, y, _ = self._prepare_xy(df, ctx)
        y_enc = self._label_encoder.transform(y)
        pred = self.predict(df)
        pred_enc = self._label_encoder.transform(pred)
        return {"accuracy": float(accuracy_score(y_enc, pred_enc))}

    def save(self, path: str) -> None:
        import joblib

        joblib.dump(
            {
                "state_dict": self._model.state_dict(),
                "features": self._feature_columns,
                "params": self.params,
                "label_encoder": self._label_encoder,
                "scaler": self._scaler,
                "input_dim": len(self._feature_columns),
                "output_dim": len(self._label_encoder.classes_),
            },
            path,
        )

    def load(self, path: str) -> None:
        import joblib

        data = joblib.load(path)
        params = MLPParams(**data["params"])
        self._model = _MLPNet(data["input_dim"], params.hidden_size, params.num_layers, data["output_dim"])
        self._model.load_state_dict(data["state_dict"])
        self._feature_columns = data["features"]
        self._label_encoder = data["label_encoder"]
        self._scaler = data["scaler"]
        self.params = data["params"]
