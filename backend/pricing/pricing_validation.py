from .barrier_options import price_barrier_mc
from .european_options import price_european_mc


def validate_european_bsm(**kwargs):
    return price_european_mc(**kwargs)


def validate_barrier_in_out_parity(
    *,
    spot,
    strike,
    maturity,
    rate,
    volatility,
    barrier,
    option_type="call",
    direction="up",
    dividend=0.0,
    paths=100000,
    steps=252,
    seed=42,
    continuous=False,
):
    prefix = "up" if direction == "up" else "down"
    out = price_barrier_mc(
        spot,
        strike,
        maturity,
        rate,
        volatility,
        barrier,
        option_type,
        f"{prefix}_and_out",
        dividend,
        paths,
        steps,
        seed,
        continuous,
    )
    inside = price_barrier_mc(
        spot,
        strike,
        maturity,
        rate,
        volatility,
        barrier,
        option_type,
        f"{prefix}_and_in",
        dividend,
        paths,
        steps,
        seed,
        continuous,
    )
    parity_sum = out["plain_mc_price"] + inside["plain_mc_price"]
    vanilla = price_european_mc(spot, strike, maturity, rate, volatility, option_type, dividend, paths, seed)
    vanilla_same_paths = out["vanilla_mc_price"]
    return {
        "knock_out_plain_price": out["plain_mc_price"],
        "knock_in_plain_price": inside["plain_mc_price"],
        "parity_sum": parity_sum,
        "vanilla_analytical_price": vanilla["analytical_price"],
        "vanilla_mc_price": vanilla_same_paths,
        "absolute_parity_error_vs_vanilla_mc": abs(parity_sum - vanilla_same_paths),
        "paths": paths,
        "continuous_monitoring": continuous,
    }
