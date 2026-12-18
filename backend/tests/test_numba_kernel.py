import numpy as np
from backend.engine.kernels_numba import terminal_gbm_kernel


def test_terminal_kernel_matches_vectorized_reference():
 rng=np.random.default_rng(5); s=np.array([100.,90.]); mu=np.array([.04,.06]); vol=np.array([.2,.25]); chol=np.linalg.cholesky(np.array([[1.,.3],[.3,1.]])); z=rng.normal(size=(30,5,2)); got=terminal_gbm_kernel(s,mu,vol,chol,z,1/252); ref=s[None,:]*np.exp(np.sum((mu-.5*vol**2)/252+vol/np.sqrt(252)*(z@chol.T),axis=1)); assert np.allclose(got,ref,rtol=1e-9,atol=1e-9)
