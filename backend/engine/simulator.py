from __future__ import annotations

import numpy as np

from .bootstrap import stationary_bootstrap
from .gbm import simulate_gbm
from .jump_diffusion import simulate_merton


def simulate(
    model, initial_prices, drift, volatility, correlation, paths, horizon, seed=42, returns=None, jump_parameters=None
):
    if model == "gbm":
        return simulate_gbm(initial_prices, drift, volatility, correlation, horizon, paths, seed=seed)
    if model == "merton":
        p = jump_parameters or {}
        return simulate_merton(initial_prices, drift, volatility, correlation, horizon, paths, seed, **p)
    if model == "bootstrap":
        if returns is None:
            raise ValueError("Historical return matrix is required for stationary bootstrap")
        sampled = stationary_bootstrap(returns, paths, horizon, seed=seed)
        return np.asarray(initial_prices)[None, None, :] * np.exp(np.cumsum(sampled, axis=1))
    raise ValueError(f"Unsupported simulation model: {model}")


def simulate_regime_switching(
    initial_prices, state_drifts, state_covariances, transition_matrix, initial_probabilities, paths, horizon, seed=42
):
    s0 = np.asarray(initial_prices, float)
    mus = np.asarray(state_drifts, float)
    covs = np.asarray(state_covariances, float)
    trans = np.asarray(transition_matrix, float)
    pi = np.asarray(initial_probabilities, float)
    k, m = mus.shape
    if trans.shape != (k, k) or covs.shape != (k, m, m) or pi.shape != (k,):
        raise ValueError("Regime parameter dimensions are inconsistent")
    if not np.allclose(trans.sum(axis=1), 1, atol=1e-7) or not np.isclose(pi.sum(), 1):
        raise ValueError("Transition rows and initial probabilities must sum to one")
    rng = np.random.default_rng(seed)
    states = np.empty((paths, horizon + 1), dtype=np.int16)
    states[:, 0] = rng.choice(k, size=paths, p=pi)
    out = np.empty((paths, horizon + 1, m))
    out[:, 0, :] = s0
    dt = 1 / 252
    chols = np.stack([np.linalg.cholesky(c) for c in covs])
    for t in range(horizon):
        z = rng.standard_normal((paths, m))
        next_states = np.empty(paths, dtype=np.int16)
        for state in range(k):
            mask = states[:, t] == state
            n = int(mask.sum())
            if n:
                next_states[mask] = rng.choice(k, size=n, p=trans[state])
        states[:, t + 1] = next_states
        for state in range(k):
            mask = next_states == state
            if mask.any():
                sigma = np.sqrt(np.maximum(np.diag(covs[state]), 0))
                correlated = z[mask] @ chols[state].T
                inc = (mus[state] - 0.5 * sigma**2) * dt + correlated * np.sqrt(dt)
                out[mask, t + 1, :] = out[mask, t, :] * np.exp(inc)
    return {
        "paths": out,
        "states": states,
        "occupancy": np.bincount(states[:, 1:].ravel(), minlength=k) / (paths * horizon),
    }


def simulate_student_t_gbm(s0, mu, sigma, corr, horizon_days=252, n_paths=10000, df=6, seed=42, dt=1 / 252):
    if df <= 2:
        raise ValueError("Student-t degrees of freedom must exceed 2 for finite covariance")
    s0 = np.asarray(s0, float)
    mu = np.asarray(mu, float)
    sigma = np.asarray(sigma, float)
    m = len(s0)
    rng = np.random.default_rng(seed)
    chol = np.linalg.cholesky(corr)
    z = rng.standard_normal((n_paths, horizon_days, m))
    u = rng.chisquare(df, (n_paths, horizon_days, 1))
    t_innov = z / np.sqrt(u / df) * np.sqrt((df - 2) / df)
    correlated = t_innov @ chol.T
    inc = (mu - 0.5 * sigma**2) * dt + sigma * np.sqrt(dt) * correlated
    return s0[None, None, :] * np.exp(np.concatenate([np.zeros((n_paths, 1, m)), np.cumsum(inc, axis=1)], axis=1))
