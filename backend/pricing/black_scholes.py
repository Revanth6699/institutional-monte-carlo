import numpy as np
from scipy.stats import norm


def black_scholes(spot, strike, maturity, rate, volatility, option_type="call", dividend=0.0):
    if min(spot, strike, volatility) <= 0 or maturity < 0:
        raise ValueError("Spot, strike, volatility must be positive and maturity non-negative")
    if maturity == 0:
        return max(spot - strike, 0.0) if option_type == "call" else max(strike - spot, 0.0)
    d1 = (np.log(spot / strike) + (rate - dividend + 0.5 * volatility**2) * maturity) / (volatility * np.sqrt(maturity))
    d2 = d1 - volatility * np.sqrt(maturity)
    disc = np.exp(-rate * maturity)
    qdisc = np.exp(-dividend * maturity)
    if option_type == "call":
        return float(spot * qdisc * norm.cdf(d1) - strike * disc * norm.cdf(d2))
    if option_type == "put":
        return float(strike * disc * norm.cdf(-d2) - spot * qdisc * norm.cdf(-d1))
    raise ValueError("option_type must be call or put")
