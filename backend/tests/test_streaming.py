import numpy as np
from backend.engine.streaming import (
    streaming_bootstrap,
    streaming_gbm,
    streaming_merton,
    streaming_regime_switching,
    streaming_student_t,
)


def test_streaming_models_return_quantiles_and_samples():
    x = streaming_gbm([100], [0.05], [0.2], np.eye(1), n_paths=250, horizon=5, chunk_size=100)
    assert (
        x["paths"] == 250
        and len(x["sample_paths"]) == 100
        and set(x["quantiles_terminal"]) == {"p05", "p50", "p95", "p99"}
    )
    y = streaming_merton([100], [0.05], [0.2], np.eye(1), n_paths=150, horizon=3, chunk_size=100)
    assert y["paths"] == 150
    z = streaming_bootstrap(
        np.random.default_rng(1).normal(0, 0.01, (100, 1)), [100], n_paths=100, horizon=4, chunk_size=50
    )
    assert z["paths"] == 100
    t = streaming_student_t([100], [0.05], [0.2], np.eye(1), n_paths=100, horizon=4, chunk_size=50, df=5)
    assert t["degrees_of_freedom"] == 5


def test_streaming_regime_switching():
    r = streaming_regime_switching(
        [100.0],
        [[0.05], [0.1]],
        [[[0.04]], [[0.09]]],
        [[0.9, 0.1], [0.2, 0.8]],
        [1.0, 0.0],
        n_paths=120,
        horizon=5,
        chunk_size=50,
        seed=3,
    )
    assert r["paths"] == 120 and len(r["regime_occupancy"]) == 2
