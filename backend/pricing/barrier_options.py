import numpy as np

from .black_scholes import black_scholes


def _sample_barrier_and_vanilla(
    spot, strike, maturity, rate, volatility, barrier, option_type, barrier_type, dividend, z, rng, continuous
):
    paths, steps = z.shape
    dt = maturity / steps
    drift = (rate - dividend - 0.5 * volatility**2) * dt
    log_paths = np.log(spot) + np.cumsum(drift + volatility * np.sqrt(dt) * z, axis=1)
    prices = np.exp(log_paths)
    terminal = prices[:, -1]
    up = "up" in barrier_type
    knock_out = "out" in barrier_type
    hit = (prices.max(axis=1) >= barrier) if up else (prices.min(axis=1) <= barrier)
    if continuous:
        start = np.concatenate([np.full((paths, 1), np.log(spot)), log_paths[:, :-1]], axis=1)
        level = np.log(barrier)
        if up:
            d0, d1 = level - start, level - log_paths
        else:
            d0, d1 = start - level, log_paths - level
        crossing = np.where((d0 > 0) & (d1 > 0), np.exp(-2 * d0 * d1 / (volatility**2 * dt)), 1.0)
        survival = np.prod(1 - np.clip(crossing, 0, 1), axis=1)
        hit = rng.random(paths) > survival
    payoff = np.maximum(terminal - strike, 0) if option_type == "call" else np.maximum(strike - terminal, 0)
    active = (~hit) if knock_out else hit
    discount = np.exp(-rate * maturity)
    barrier_values = discount * payoff * active
    vanilla_values = discount * payoff
    return barrier_values, vanilla_values


def price_barrier_mc(
    spot,
    strike,
    maturity,
    rate,
    volatility,
    barrier,
    option_type="call",
    barrier_type="up_and_out",
    dividend=0.0,
    paths=100000,
    steps=252,
    seed=42,
    continuous=False,
):
    if barrier <= 0:
        raise ValueError("Barrier must be positive")
    if volatility <= 0 or maturity <= 0 or steps < 2:
        raise ValueError("Positive volatility, maturity and at least two monitoring steps are required")
    if barrier_type not in {"up_and_out", "up_and_in", "down_and_out", "down_and_in"}:
        raise ValueError("Unsupported barrier type")
    rng = np.random.default_rng(seed)
    pairs = paths // 2
    z0 = rng.standard_normal((pairs, steps))
    z = np.concatenate([z0, -z0], axis=0)
    barrier_values, vanilla_values = _sample_barrier_and_vanilla(
        spot, strike, maturity, rate, volatility, barrier, option_type, barrier_type, dividend, z, rng, continuous
    )
    target_pairs = (barrier_values[:pairs] + barrier_values[pairs:]) / 2
    control_pairs = (vanilla_values[:pairs] + vanilla_values[pairs:]) / 2
    vanilla_pairs = control_pairs.copy()

    # Independent pilot sample estimates beta; the vanilla option has an exact BSM expectation.
    pilot_pairs = max(500, min(paths // 10, 5000))
    pilot_z0 = rng.standard_normal((pilot_pairs, steps))
    pilot_barrier, pilot_vanilla = _sample_barrier_and_vanilla(
        spot,
        strike,
        maturity,
        rate,
        volatility,
        barrier,
        option_type,
        barrier_type,
        dividend,
        np.concatenate([pilot_z0, -pilot_z0], axis=0),
        rng,
        continuous,
    )
    pilot_target = (pilot_barrier[:pilot_pairs] + pilot_barrier[pilot_pairs:]) / 2
    pilot_control = (pilot_vanilla[:pilot_pairs] + pilot_vanilla[pilot_pairs:]) / 2
    beta = (
        float(np.cov(pilot_target, pilot_control, ddof=1)[0, 1] / np.var(pilot_control, ddof=1))
        if np.var(pilot_control, ddof=1) > 0
        else 0.0
    )
    expected_control = black_scholes(spot, strike, maturity, rate, volatility, option_type, dividend)
    adjusted = target_pairs - beta * (control_pairs - expected_control)
    plain = target_pairs.copy()

    if paths % 2:
        extra_z = rng.standard_normal((1, steps))
        extra_target, extra_control = _sample_barrier_and_vanilla(
            spot,
            strike,
            maturity,
            rate,
            volatility,
            barrier,
            option_type,
            barrier_type,
            dividend,
            extra_z,
            rng,
            continuous,
        )
        adjusted = np.concatenate([adjusted, extra_target - beta * (extra_control - expected_control)])
        plain = np.concatenate([plain, extra_target])
        vanilla_pairs = np.concatenate([vanilla_pairs, extra_control])

    price = float(adjusted.mean())
    se = float(adjusted.std(ddof=1) / np.sqrt(len(adjusted)))
    plain_price = float(plain.mean())
    variance_reduction = (
        float(np.var(plain, ddof=1) / np.var(adjusted, ddof=1)) if np.var(adjusted, ddof=1) > 0 else float("inf")
    )
    return {
        "price": price,
        "plain_mc_price": plain_price,
        "vanilla_mc_price": float(vanilla_pairs.mean()),
        "mcse": se,
        "confidence_interval": [price - 1.96 * se, price + 1.96 * se],
        "paths": paths,
        "barrier": barrier,
        "barrier_type": barrier_type,
        "continuous_monitoring_bridge": continuous,
        "antithetic_variates": True,
        "control_variate": {
            "control": "vanilla European option payoff",
            "analytical_expectation": expected_control,
            "beta": beta,
            "pilot_pair_count": pilot_pairs,
            "variance_reduction_ratio": variance_reduction,
        },
        "independent_pair_estimators": len(adjusted),
    }
