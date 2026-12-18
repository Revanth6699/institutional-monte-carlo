import numpy as np

from .black_scholes import black_scholes


def _payoff(st, strike, option_type):
    return np.maximum(st - strike, 0) if option_type == "call" else np.maximum(strike - st, 0)


def price_european_mc(
    spot, strike, maturity, rate, volatility, option_type="call", dividend=0.0, paths=200000, seed=42
):
    rng = np.random.default_rng(seed)
    drift = rate - dividend - 0.5 * volatility**2
    scale = volatility * np.sqrt(maturity)
    discount = np.exp(-rate * maturity)
    expected_control = spot * np.exp(-dividend * maturity)
    # Independent pilot paths estimate the stock control coefficient.
    pilot_n = max(1000, min(paths // 10, 10000))
    zp = rng.standard_normal(pilot_n)
    stp = spot * np.exp(drift * maturity + scale * zp)
    xp = discount * _payoff(stp, strike, option_type)
    yp = discount * stp
    beta = float(np.cov(xp, yp, ddof=1)[0, 1] / np.var(yp, ddof=1)) if np.var(yp, ddof=1) > 0 else 0.0
    pairs = paths // 2
    z = rng.standard_normal(pairs)
    z_all = np.concatenate([z, -z])
    st = spot * np.exp(drift * maturity + scale * z_all)
    x = discount * _payoff(st, strike, option_type)
    y = discount * st
    if paths % 2:
        z_extra = rng.standard_normal(1)
        st_extra = spot * np.exp(drift * maturity + scale * z_extra)
        x = np.concatenate([x, discount * _payoff(st_extra, strike, option_type)])
        y = np.concatenate([y, discount * st_extra])
    adjusted = x - beta * (y - expected_control)
    pair_adjusted = (adjusted[:pairs] + adjusted[pairs : 2 * pairs]) / 2
    pair_plain = (x[:pairs] + x[pairs : 2 * pairs]) / 2
    if paths % 2:
        pair_adjusted = np.concatenate([pair_adjusted, adjusted[-1:]])
        pair_plain = np.concatenate([pair_plain, x[-1:]])
    price = float(pair_adjusted.mean())
    se = float(pair_adjusted.std(ddof=1) / np.sqrt(len(pair_adjusted)))
    plain = float(pair_plain.mean())
    plain_se = float(pair_plain.std(ddof=1) / np.sqrt(len(pair_plain)))
    analytic = black_scholes(spot, strike, maturity, rate, volatility, option_type, dividend)
    variance_reduction = (
        float(np.var(pair_plain, ddof=1) / np.var(pair_adjusted, ddof=1))
        if np.var(pair_adjusted, ddof=1) > 0
        else float("inf")
    )
    return {
        "price": price,
        "plain_mc_price": plain,
        "analytical_price": analytic,
        "absolute_error": abs(price - analytic),
        "relative_error": abs(price - analytic) / max(abs(analytic), 1e-12),
        "mcse": se,
        "confidence_interval": [price - 1.96 * se, price + 1.96 * se],
        "plain_mcse": plain_se,
        "control_variate": {
            "control": "discounted terminal underlying",
            "expected_control": expected_control,
            "beta": beta,
            "pilot_paths": pilot_n,
            "variance_reduction_ratio": variance_reduction,
        },
        "antithetic_variates": True,
        "paths": paths,
        "seed": seed,
    }
