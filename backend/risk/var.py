import numpy as np


def historical_var(returns, confidence=0.95):
    x = np.asarray(returns, float)
    x = x[np.isfinite(x)]
    return float(-np.quantile(x, 1 - confidence))


def parametric_var(returns, confidence=0.95):
    from scipy.stats import norm

    x = np.asarray(returns, float)
    x = x[np.isfinite(x)]
    return float(-(x.mean() + norm.ppf(1 - confidence) * x.std(ddof=1)))


def monte_carlo_var(pnl, confidence=0.95):
    x = np.asarray(pnl, float)
    x = x[np.isfinite(x)]
    return float(-np.quantile(x, 1 - confidence))


def regime_conditioned_var(returns, regime_labels, regime_probabilities, confidence=0.99):
    x = np.asarray(returns, float)
    states = np.asarray(regime_labels, int)
    probabilities = np.asarray(regime_probabilities, float)
    if x.ndim != 1 or len(x) != len(states) or probabilities.ndim != 1:
        raise ValueError("Returns, state labels and state probabilities do not align")
    result = {}
    for state, p in enumerate(probabilities):
        sample = x[states == state]
        if len(sample):
            result[str(state)] = {
                "probability": float(p),
                "observations": int(len(sample)),
                "var": float(-np.quantile(sample, 1 - confidence)),
            }
    return {
        "confidence": confidence,
        "by_regime": result,
        "method": "empirical conditional quantile by inferred regime",
    }
