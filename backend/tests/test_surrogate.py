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


def test_financial_target_generator_returns_cvar_delta_and_gamma():
    from backend.ml_models.surrogate_pricer import financial_target_matrix

    features = np.array([[100.0, 100.0, 0.2, 0.03, 1.0, 0.05, 0.15, 1_000_000.0]])
    targets = financial_target_matrix(features, option_type="call", confidence_level=0.99)

    assert targets.shape == (1, 3)
    assert np.isfinite(targets).all()
    assert targets[0, 0] > 0
    assert 0 < targets[0, 1] < 1
    assert targets[0, 2] > 0


def test_financial_target_generator_rejects_invalid_market_domains():
    from backend.ml_models.surrogate_pricer import financial_target_matrix

    with pytest.raises(ValueError):
        financial_target_matrix(np.ones((3, 7)))
    invalid = np.array([[100.0, 100.0, 0.0, 0.03, 1.0, 0.05, 0.15, 1_000_000.0]])
    with pytest.raises(ValueError):
        financial_target_matrix(invalid)
