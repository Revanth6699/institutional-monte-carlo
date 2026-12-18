import numpy as np
from scipy.stats import chi2


def kupiec_test(violations, alpha=0.01):
    v = np.asarray(violations, bool)
    n = len(v)
    x = int(v.sum())
    phat = x / n if n else 0.0
    p = alpha

    def ll(q):
        return x * np.log(max(q, 1e-15)) + (n - x) * np.log(max(1 - q, 1e-15))

    lr = max(0.0, -2 * (ll(p) - ll(phat))) if n else float("nan")
    return {
        "violations": x,
        "observations": n,
        "violation_rate": phat,
        "expected_rate": p,
        "lr_statistic": lr,
        "p_value": float(1 - chi2.cdf(lr, 1)) if n else None,
    }


def christoffersen_test(violations):
    v = np.asarray(violations, bool).astype(int)
    n00 = n01 = n10 = n11 = 0
    for a, b in zip(v[:-1], v[1:]):
        if a == 0 and b == 0:
            n00 += 1
        elif a == 0 and b == 1:
            n01 += 1
        elif a == 1 and b == 0:
            n10 += 1
        else:
            n11 += 1
    p01 = n01 / max(n00 + n01, 1)
    p11 = n11 / max(n10 + n11, 1)
    p = (n01 + n11) / max(len(v) - 1, 1)
    ll0 = (n00 + n10) * np.log(max(1 - p, 1e-15)) + (n01 + n11) * np.log(max(p, 1e-15))
    ll1 = (
        n00 * np.log(max(1 - p01, 1e-15))
        + n01 * np.log(max(p01, 1e-15))
        + n10 * np.log(max(1 - p11, 1e-15))
        + n11 * np.log(max(p11, 1e-15))
    )
    lr = max(0.0, -2 * (ll0 - ll1))
    return {"lr_independence": lr, "p_value": float(1 - chi2.cdf(lr, 1)), "transition_counts": [n00, n01, n10, n11]}


def rolling_historical_var_backtest(asset_returns, weights, confidence=0.99, window=250):
    r = np.asarray(asset_returns, float)
    w = np.asarray(weights, float)
    if r.ndim != 2 or r.shape[1] != len(w):
        raise ValueError("Return matrix and weights do not align")
    portfolio = r @ w
    minimum = max(30, int(window))
    forecasts = []
    realized = []
    for t in range(minimum, len(portfolio)):
        forecasts.append(float(-np.quantile(portfolio[t - minimum : t], 1 - confidence)))
        realized.append(float(-portfolio[t]))
    if not forecasts:
        raise ValueError("Insufficient observations for the selected rolling window")
    violations = np.asarray(realized) > np.asarray(forecasts)
    kupiec = kupiec_test(violations, 1 - confidence)
    christoffersen = christoffersen_test(violations)
    lrcc = kupiec["lr_statistic"] + christoffersen["lr_independence"]
    return {
        "confidence": confidence,
        "window": minimum,
        "forecasts": len(forecasts),
        "violations": int(violations.sum()),
        "forecast_var": forecasts,
        "realized_losses": realized,
        "kupiec": kupiec,
        "christoffersen": christoffersen,
        "conditional_coverage": {"lr_statistic": float(lrcc), "p_value": float(1 - chi2.cdf(lrcc, 2))},
        "method": "chronological one-step-ahead historical VaR with a rolling estimation window",
    }
