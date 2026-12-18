import numpy as np
from backend.engine.streaming import streaming_gbm


def test_streaming_reproducible():
    kw = dict(s0=[100], mu=[0.05], sigma=[0.2], corr=np.eye(1), n_paths=500, horizon=5, chunk_size=100, seed=7)
    a = streaming_gbm(**kw)
    b = streaming_gbm(**kw)
    assert np.allclose(a["mean_terminal"], b["mean_terminal"])
