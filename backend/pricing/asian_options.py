import numpy as np
from scipy.stats import norm


def _payoffs(spot, strike, maturity, rate, volatility, option_type, dividend, z, steps):
    dt = maturity / steps
    drift = (rate - dividend - 0.5 * volatility**2) * dt
    paths = spot * np.exp(np.cumsum(drift + volatility * np.sqrt(dt) * z, axis=1))
    arithmetic = paths.mean(axis=1)
    geometric = np.exp(np.log(paths).mean(axis=1))
    if option_type == "call":
        target = np.maximum(arithmetic - strike, 0)
        control = np.maximum(geometric - strike, 0)
    elif option_type == "put":
        target = np.maximum(strike - arithmetic, 0)
        control = np.maximum(strike - geometric, 0)
    else:
        raise ValueError("option_type must be call or put")
    discount = np.exp(-rate * maturity)
    return discount * target, discount * control


def _geometric_asian_expectation(spot, strike, maturity, rate, volatility, option_type, dividend, steps):
    times = maturity * np.arange(1, steps + 1) / steps
    mean_log = np.log(spot) + np.mean((rate - dividend - 0.5 * volatility**2) * times)
    variance_log = volatility**2 * np.minimum.outer(times, times).sum() / steps**2
    std = np.sqrt(max(variance_log, 1e-16))
    d1 = (mean_log - np.log(strike) + variance_log) / std
    d2 = d1 - std
    expected_geometric = np.exp(mean_log + 0.5 * variance_log)
    discount = np.exp(-rate * maturity)
    if option_type == "call":
        return float(discount * (expected_geometric * norm.cdf(d1) - strike * norm.cdf(d2)))
    return float(discount * (strike * norm.cdf(-d2) - expected_geometric * norm.cdf(-d1)))


def price_asian_mc(
    spot, strike, maturity, rate, volatility, option_type="call", dividend=0.0, paths=100000, steps=52, seed=42
):
    rng = np.random.default_rng(seed)
    pairs = paths // 2
    z0 = rng.standard_normal((pairs, steps))
    z = np.concatenate([z0, -z0], axis=0)
    target, control = _payoffs(spot, strike, maturity, rate, volatility, option_type, dividend, z, steps)
    target_pairs = (target[:pairs] + target[pairs:]) / 2
    control_pairs = (control[:pairs] + control[pairs:]) / 2

    # Independent antithetic pilot estimates the control coefficient.
    pilot_pairs = max(500, min(paths // 10, 5000))
    pilot_z0 = rng.standard_normal((pilot_pairs, steps))
    pilot_target, pilot_control = _payoffs(
        spot, strike, maturity, rate, volatility, option_type, dividend, np.concatenate([pilot_z0, -pilot_z0]), steps
    )
    px = (pilot_target[:pilot_pairs] + pilot_target[pilot_pairs:]) / 2
    py = (pilot_control[:pilot_pairs] + pilot_control[pilot_pairs:]) / 2
    beta = float(np.cov(px, py, ddof=1)[0, 1] / np.var(py, ddof=1)) if np.var(py, ddof=1) > 0 else 0.0
    expected_control = _geometric_asian_expectation(
        spot, strike, maturity, rate, volatility, option_type, dividend, steps
    )
    adjusted = target_pairs - beta * (control_pairs - expected_control)
    plain = target_pairs.copy()

    if paths % 2:
        extra_z = rng.standard_normal((1, steps))
        extra_target, extra_control = _payoffs(
            spot, strike, maturity, rate, volatility, option_type, dividend, extra_z, steps
        )
        adjusted = np.concatenate([adjusted, extra_target - beta * (extra_control - expected_control)])
        plain = np.concatenate([plain, extra_target])

    price = float(adjusted.mean())
    se = float(adjusted.std(ddof=1) / np.sqrt(len(adjusted)))
    plain_price = float(plain.mean())
    variance_reduction = (
        float(np.var(plain, ddof=1) / np.var(adjusted, ddof=1)) if np.var(adjusted, ddof=1) > 0 else float("inf")
    )
    return {
        "price": price,
        "plain_mc_price": plain_price,
        "mcse": se,
        "confidence_interval": [price - 1.96 * se, price + 1.96 * se],
        "paths": paths,
        "steps": steps,
        "monitoring": "equally spaced arithmetic average",
        "antithetic_variates": True,
        "control_variate": {
            "control": "geometric-average Asian option",
            "analytical_expectation": expected_control,
            "beta": beta,
            "pilot_pair_count": pilot_pairs,
            "variance_reduction_ratio": variance_reduction,
        },
        "independent_pair_estimators": len(adjusted),
    }
