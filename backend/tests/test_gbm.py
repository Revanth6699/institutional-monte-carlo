import numpy as np
from backend.engine.gbm import simulate_gbm


def test_gbm_positive_and_reproducible():
    a = simulate_gbm([100], [0.05], [0.2], [[1]], n_paths=2000, horizon_days=20, seed=2)
    b = simulate_gbm([100], [0.05], [0.2], [[1]], n_paths=2000, horizon_days=20, seed=2)
    assert np.all(a > 0)
    assert np.array_equal(a, b)


def test_gbm_theoretical_terminal_mean():
    mu = 0.07
    result = simulate_gbm([100.0], [mu], [0.2], [[1.0]], horizon_days=252, n_paths=30000, seed=11)
    empirical = float(result[:, -1, 0].mean())
    theoretical = 100.0 * np.exp(mu)
    assert abs(empirical - theoretical) / theoretical < 0.015
