import pandas as pd


def unified_business_index(start, end):
    # This is a valuation index, not an assertion that every exchange traded.
    return pd.date_range(start=start, end=end, freq="B", tz="UTC")


def align_with_availability(frames: dict[str, pd.Series]):
    values = pd.concat(frames, axis=1, join="outer").sort_index()
    return values, values.notna()


def align_market_prices(frames: dict[str, pd.Series]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Outer-join market observations and forward-fill the valuation panel.

    The returned availability mask preserves which values were actually
    observed by each provider. Forward-filled values are for common-calendar
    valuation and must not be mistaken for fresh provider observations.
    """
    if not frames:
        raise ValueError("At least one market price series is required")
    observed = pd.concat(frames, axis=1, join="outer").sort_index()
    if observed.index.has_duplicates:
        raise ValueError("Market price series contain duplicate timestamps")
    aligned = observed.ffill()
    return aligned, observed.notna()
