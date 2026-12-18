import numpy as np
from backend.engine.kernels_numba import terminal_gbm_kernel


def test_terminal_kernel_matches_vectorized_reference():
    rng = np.random.default_rng(5)
    s = np.array([100.0, 90.0])
    mu = np.array([0.04, 0.06])
    vol = np.array([0.2, 0.25])
    chol = np.linalg.cholesky(np.array([[1.0, 0.3], [0.3, 1.0]]))
    z = rng.normal(size=(30, 5, 2))
    got = terminal_gbm_kernel(s, mu, vol, chol, z, 1 / 252)
    ref = s[None, :] * np.exp(np.sum((mu - 0.5 * vol**2) / 252 + vol / np.sqrt(252) * (z @ chol.T), axis=1))
    assert np.allclose(got, ref, rtol=1e-9, atol=1e-9)
