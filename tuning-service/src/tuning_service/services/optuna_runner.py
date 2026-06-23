"""Optuna 搜索空间与采样器工具。"""

from __future__ import annotations

from typing import Any

import optuna
from optuna.importance import FanovaImportanceEvaluator
from optuna.pruners import HyperbandPruner, MedianPruner
from optuna.samplers import GridSampler, RandomSampler, TPESampler


def build_sampler(name: str, search_space: dict[str, Any]) -> optuna.samplers.BaseSampler:
    """根据名称构建 Optuna 采样器。"""
    if name == "grid":
        grid_space: dict[str, list[Any]] = {}
        for key, spec in search_space.items():
            if spec.get("type") == "categorical":
                grid_space[key] = spec.get("choices", [])
            elif spec.get("type") == "int":
                low = int(spec["low"])
                high = int(spec["high"])
                step = int(spec.get("step") or 1)
                grid_space[key] = list(range(low, high + 1, step))
            elif spec.get("type") == "float":
                low = float(spec["low"])
                high = float(spec["high"])
                step = float(spec.get("step") or (high - low) / 5)
                values = []
                current = low
                while current <= high + 1e-9:
                    values.append(round(current, 6))
                    current += step
                grid_space[key] = values
        return GridSampler(grid_space)
    if name == "random":
        return RandomSampler()
    return TPESampler()


def build_pruner(name: str | None) -> optuna.pruners.BasePruner | None:
    """构建剪枝器。"""
    if name == "median":
        return MedianPruner()
    if name == "hyperband":
        return HyperbandPruner()
    return None


def suggest_params(trial: optuna.Trial, search_space: dict[str, Any]) -> dict[str, Any]:
    """根据搜索空间从 Optuna Trial 采样超参数。"""
    params: dict[str, Any] = {}
    for key, spec in search_space.items():
        ptype = spec.get("type")
        if ptype == "int":
            params[key] = trial.suggest_int(
                key,
                int(spec["low"]),
                int(spec["high"]),
                step=int(spec.get("step") or 1),
                log=bool(spec.get("log")),
            )
        elif ptype == "float":
            params[key] = trial.suggest_float(
                key,
                float(spec["low"]),
                float(spec["high"]),
                step=spec.get("step"),
                log=bool(spec.get("log")),
            )
        elif ptype == "categorical":
            params[key] = trial.suggest_categorical(key, spec.get("choices", []))
        else:
            raise ValueError(f"不支持的搜索空间类型: {ptype}")
    return params


def compute_importances(study: optuna.Study) -> dict[str, float]:
    """计算超参数重要性。"""
    completed = [t for t in study.trials if t.state == optuna.trial.TrialState.COMPLETE and t.value is not None]
    if len(completed) < 2:
        return {}
    try:
        evaluator = FanovaImportanceEvaluator()
        return optuna.importance.get_param_importances(study, evaluator=evaluator)
    except Exception:
        return {}
