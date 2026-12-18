from importlib.util import find_spec

import numpy as np
import pytest
from backend.ml_models.model_validation import transition_frequency
from backend.ml_models.regime_hmm import RegimeHMM


def test_transition_frequency():
    x = transition_frequency([0, 1, 1, 0], 2)
    assert np.allclose(x.sum(axis=1), 1)


def test_hmm_rolling_feature_matrix():
    x = np.random.default_rng(1).normal(size=(100, 3))
    f = RegimeHMM._features(x)
    assert f.shape == (100, 4) and np.isfinite(f).all()


def test_hmm_fit_or_explicit_missing_dependency():
    x = np.random.default_rng(3).normal(0, 0.01, (400, 2))

    if find_spec("hmmlearn") is None:
        with pytest.raises(RuntimeError):
            RegimeHMM().fit(x)
    else:
        model = RegimeHMM(seed=4)
        status = model.fit(x)
        p = model.filtered_probabilities(x)
        assert status["fitted"] and p.shape == (400, 3) and np.allclose(p.sum(axis=1), 1, atol=1e-6)
