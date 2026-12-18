import numpy as np
from backend.engine.covariance import nearest_correlation


def test_nearest_correlation_psd():
    r = nearest_correlation(np.array([[1, 1.2], [1.2, 1.0]]))
    assert np.allclose(np.diag(r["matrix"]), 1)
    assert np.linalg.eigvalsh(r["matrix"]).min() > -1e-8
