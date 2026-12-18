import numpy as np
from backend.engine.bootstrap import stationary_bootstrap


def test_stationary_bootstrap_shape():
    x = np.random.default_rng(1).normal(size=(200, 2))
    y = stationary_bootstrap(x, 100, 20, 5, 3)
    assert y.shape == (100, 20, 2)
