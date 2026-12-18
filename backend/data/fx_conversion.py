import pandas as pd


def usd_to_inr(prices_usd: pd.Series, usdinr: pd.Series) -> pd.Series:
    if prices_usd.empty:
        return prices_usd.copy()
    if (prices_usd.dropna() <= 0).any() or (usdinr.dropna() <= 0).any():
        raise ValueError("USD prices and INR-per-USD FX rates must be positive")
    combined = pd.concat(
        {"price": prices_usd, "fx": usdinr},
        axis=1,
        join="outer",
    ).sort_index()
    aligned_fx = combined["fx"].ffill().reindex(prices_usd.index)
    # Preserve missing FX coverage as missing prices; the common-calendar
    # alignment will begin at the first date on which both series are covered.
    # Yahoo INR=X is quoted as INR per USD.
    converted = prices_usd * aligned_fx
    converted.name = prices_usd.name
    return converted
