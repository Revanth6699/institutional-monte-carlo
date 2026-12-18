import numpy as np


def portfolio_pnl(asset_returns, weights, initial_capital=1_000_000):
    r = np.asarray(asset_returns, float)
    w = np.asarray(weights, float)
    if r.ndim != 2 or r.shape[1] != len(w):
        raise ValueError("Weights must match asset columns")
    pnl = (r @ w) * initial_capital
    return pnl


def risk_contributions(covariance, weights):
    c = np.atleast_2d(np.asarray(covariance, float))
    w = np.asarray(weights, float)
    variance = float(w @ c @ w)
    vol = np.sqrt(max(variance, 0))
    marginal = c @ w / max(vol, 1e-15)
    component = w * marginal
    return {
        "portfolio_volatility": float(vol),
        "marginal_volatility": marginal.tolist(),
        "component_volatility": component.tolist(),
        "contribution_sum": float(component.sum()),
    }
