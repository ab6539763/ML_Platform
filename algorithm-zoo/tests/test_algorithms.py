"""算法库单元测试。"""

import pandas as pd

from algorithm_zoo import get_algorithm, list_algorithms


def _sample_df() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "f1": [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0],
            "f2": [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8],
            "label": [0, 0, 0, 1, 1, 1, 1, 0],
        }
    )


def test_list_algorithms():
    algos = list_algorithms()
    names = {a["name"] for a in algos}
    assert "random_forest_classifier" in names
    assert "mlp_classifier" in names


def test_random_forest_train():
    from algorithm_zoo.base import TrainContext

    algo = get_algorithm("random_forest_classifier", {"n_estimators": 10})
    metrics = algo.fit(_sample_df(), TrainContext(target_column="label"))
    assert "val_accuracy" in metrics
    assert metrics["val_accuracy"] >= 0


def test_mlp_train():
    from algorithm_zoo.base import TrainContext

    algo = get_algorithm("mlp_classifier", {"epochs": 3, "hidden_size": 16})
    metrics = algo.fit(_sample_df(), TrainContext(target_column="label"))
    assert "val_accuracy" in metrics
