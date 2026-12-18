import numpy as np


def simulate_gbm(s0, mu, sigma, corr, horizon_days=252, n_paths=10000, steps=None, seed=42, dt=None, antithetic=False):
    s0 = np.asarray(s0, float)
    mu = np.asarray(mu, float)
    sigma = np.asarray(sigma, float)
    m = len(s0)
    if np.any(s0 <= 0) or np.any(sigma < 0):
        raise ValueError("Initial prices must be positive and volatility non-negative")
    if not (len(mu) == len(sigma) == m):
        raise ValueError("Asset parameter dimensions do not match")
    steps = steps or horizon_days
    dt = dt or 1 / 252
    L = np.linalg.cholesky(np.asarray(corr, float))
    rng = np.random.default_rng(seed)
    if antithetic:
        half = (n_paths + 1) // 2
        z = rng.standard_normal((half, steps, m))
        z = np.concatenate([z, -z], axis=0)[:n_paths]
    else:
        z = rng.standard_normal((n_paths, steps, m))
    correlated = z @ L.T
    increments = (mu - 0.5 * sigma**2) * dt + sigma * np.sqrt(dt) * correlated
    log_paths = np.concatenate([np.zeros((n_paths, 1, m)), np.cumsum(increments, axis=1)], axis=1)
    return s0[None, None, :] * np.exp(log_paths)


def estimate_gbm_parameters(returns):
    x = np.asarray(returns, float)
    x = x[np.isfinite(x).all(axis=1)]
    return x.mean(axis=0) * 252, x.std(axis=0, ddof=1) * np.sqrt(252), np.atleast_2d(np.corrcoef(x, rowvar=False))


def risk_neutral_drift(risk_free_rate, dividend_yield=0.0):
    rates = np.asarray(risk_free_rate, float)
    dividends = np.asarray(dividend_yield, float)
    return rates - dividends
