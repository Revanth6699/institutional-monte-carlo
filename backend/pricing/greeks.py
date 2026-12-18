import numpy as np
from scipy.stats import norm


def black_scholes_greeks(s, k, t, r, v, option_type="call", q=0.0):
    if t <= 0 or v <= 0:
        raise ValueError("Positive maturity and volatility required")
    d1 = (np.log(s / k) + (r - q + 0.5 * v * v) * t) / (v * np.sqrt(t))
    d2 = d1 - v * np.sqrt(t)
    discq = np.exp(-q * t)
    discr = np.exp(-r * t)
    gamma = discq * norm.pdf(d1) / (s * v * np.sqrt(t))
    vega = s * discq * norm.pdf(d1) * np.sqrt(t) / 100
    if option_type == "call":
        delta = discq * norm.cdf(d1)
        theta = (
            -s * discq * norm.pdf(d1) * v / (2 * np.sqrt(t))
            - r * k * discr * norm.cdf(d2)
            + q * s * discq * norm.cdf(d1)
        ) / 365
        rho = k * t * discr * norm.cdf(d2) / 100
    elif option_type == "put":
        delta = discq * (norm.cdf(d1) - 1)
        theta = (
            -s * discq * norm.pdf(d1) * v / (2 * np.sqrt(t))
            + r * k * discr * norm.cdf(-d2)
            - q * s * discq * norm.cdf(-d1)
        ) / 365
        rho = -k * t * discr * norm.cdf(-d2) / 100
    else:
        raise ValueError("option_type must be call or put")
    return {
        "delta": float(delta),
        "gamma": float(gamma),
        "vega_per_1pct": float(vega),
        "theta_per_day": float(theta),
        "rho_per_1pct": float(rho),
    }


def finite_difference_greeks(price_function, spot, relative_step=0.005):
    h = max(abs(spot) * relative_step, 1e-5)
    p0 = float(price_function(spot))
    pp = float(price_function(spot + h))
    pm = float(price_function(spot - h))
    return {
        "delta": (pp - pm) / (2 * h),
        "gamma": (pp - 2 * p0 + pm) / (h * h),
        "method": "central finite differences with common random seed supplied by caller",
        "spot_bump": h,
    }
