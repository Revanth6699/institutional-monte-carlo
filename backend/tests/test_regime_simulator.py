import numpy as np
from backend.engine.simulator import simulate_regime_switching


def test_regime_switching_paths_and_occupancy():
    r = simulate_regime_switching(
        [100.0], [[0.05], [0.1]], [[[0.04]], [[0.09]]], [[0.9, 0.1], [0.2, 0.8]], [1.0, 0.0], 100, 20, seed=4
    )
    assert r["paths"].shape == (100, 21, 1)
    assert np.all(r["paths"] > 0)
    assert np.isclose(r["occupancy"].sum(), 1)
