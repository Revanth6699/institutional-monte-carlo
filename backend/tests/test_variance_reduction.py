import numpy as np
from backend.engine.variance_red import control_variate


def test_control_variate():
    rng = np.random.default_rng(1)
    y = rng.normal(size=5000)
    x = 2 * y + rng.normal(scale=0.1, size=5000)
    r = control_variate(x, y, 0)
    assert r["adjusted_variance"] < r["plain_variance"]
