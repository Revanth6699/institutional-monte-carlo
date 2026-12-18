import numpy as np
from backend.engine.jump_diffusion import calibrate_jump_mle, simulate_merton


def test_merton_dimensions_and_positive_prices():
    p = simulate_merton([100], [0.05], [0.2], [[1]], horizon_days=10, n_paths=100, seed=1)
    assert p.shape == (100, 11, 1)
    assert (p > 0).all()


def test_jump_mle_returns_parameters():
    x = np.random.default_rng(2).normal(0, 0.01, 300)
    r = calibrate_jump_mle(x)
    assert r["intensity"] > 0 and r["jump_volatility"] > 0
