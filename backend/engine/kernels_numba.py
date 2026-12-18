from typing import Any

import numpy as np

try:
    from numba import njit, prange

    NUMBA_AVAILABLE = True

    @njit(parallel=True, cache=True)
    def _terminal_gbm_numba(s0, mu, sigma, chol, z, dt):
        n, steps, m = z.shape
        out = np.empty((n, m))

        for p in prange(n):
            logp = np.zeros(m)

            for t in range(steps):
                for j in range(m):
                    shock = 0.0
                    for k in range(m):
                        shock += z[p, t, k] * chol[j, k]

                    logp[j] += (mu[j] - 0.5 * sigma[j] * sigma[j]) * dt + sigma[j] * np.sqrt(dt) * shock

            for j in range(m):
                out[p, j] = s0[j] * np.exp(logp[j])

        return out

except Exception:
    NUMBA_AVAILABLE = False


def _terminal_gbm_numpy(s0, mu, sigma, chol, z, dt):
    correlated = z @ chol.T
    return s0[None, :] * np.exp(
        np.sum(
            (mu - 0.5 * sigma**2) * dt + sigma * np.sqrt(dt) * correlated,
            axis=1,
        )
    )


terminal_gbm_kernel: Any = _terminal_gbm_numba if NUMBA_AVAILABLE else _terminal_gbm_numpy
