import numpy as np


def stationary_bootstrap(returns, n_paths=10000, horizon=252, mean_block_length=10, seed=42):
    x = np.asarray(returns, float)
    x = x[np.isfinite(x).all(axis=1)]
    if len(x) < 2 or mean_block_length < 1:
        raise ValueError("Invalid bootstrap input")
    rng = np.random.default_rng(seed)
    n = len(x)
    out = np.empty((n_paths, horizon, x.shape[1]))
    p = 1 / mean_block_length
    for path in range(n_paths):
        idx = int(rng.integers(n))
        for t in range(horizon):
            out[path, t] = x[idx]
            idx = int(rng.integers(n)) if rng.random() < p else (idx + 1) % n
    return out
