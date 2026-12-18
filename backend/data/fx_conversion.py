import pandas as pd


def usd_to_inr(prices_usd: pd.Series, usdinr: pd.Series) -> pd.Series:
    aligned = usdinr.reindex(prices_usd.index)
    if aligned.isna().any():
        raise ValueError("FX series does not cover all price observations")
    # Yahoo INR=X is INR per USD; verify source convention before using.
    return prices_usd * aligned
