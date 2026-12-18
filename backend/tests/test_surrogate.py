from importlib.util import find_spec

import numpy as np
import pytest
from backend.ml_models.surrogate_pricer import Surrogate


def test_lightgbm_surrogate_training_and_prediction():
    if find_spec("lightgbm") is None:
        pytest.skip("LightGBM is not installed in the validation environment")

    model = Surrogate(seed=3)
    result = model.train(
        [0.0, 0.0],
        [1.0, 1.0],
        lambda x: np.column_stack([x[:, 0] + x[:, 1]]),
        n_samples=200,
    )
    prediction = model.predict([0.25, 0.5])

    assert result["training_samples"] == 160
    assert "target_0" in prediction
