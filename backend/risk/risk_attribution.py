import numpy as np
from scipy.stats import norm

from .portfolio import risk_contributions


def component_risk(covariance, weights):
    return risk_contributions(covariance, weights)


def full_risk_attribution(asset_returns, weights, confidence=0.99):
    r = np.asarray(asset_returns, float)
    w = np.asarray(weights, float)
    if r.ndim != 2 or r.shape[1] != len(w):
        raise ValueError("Return matrix and portfolio weights do not align")
    covariance = np.atleast_2d(np.cov(r, rowvar=False))
    portfolio_variance = float(w @ covariance @ w)
    sigma = float(np.sqrt(max(portfolio_variance, 0.0)))

    z = float(norm.ppf(confidence))
    marginal = z * (covariance @ w) / max(sigma, 1e-15)
    component = w * marginal
    asset_losses = -(r * w[None, :])
    portfolio_losses = asset_losses.sum(axis=1)
    threshold = float(np.quantile(portfolio_losses, confidence))
    tail = asset_losses[portfolio_losses >= threshold]
    es_component = tail.mean(axis=0) if len(tail) else np.zeros(len(w))
    return {
        "portfolio_volatility": sigma,
        "component_var": component.tolist(),
        "marginal_var": marginal.tolist(),
        "component_var_sum": float(component.sum()),
        "component_expected_shortfall": es_component.tolist(),
        "component_expected_shortfall_sum": float(es_component.sum()),
        "expected_shortfall_tail_count": int(len(tail)),
        "confidence": confidence,
    }
