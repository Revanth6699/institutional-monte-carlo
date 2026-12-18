import pandas as pd


def unified_business_index(start, end):
    # Exchange calendars differ; this is a union business-day valuation index, not an assertion that every exchange traded.
    return pd.date_range(start=start, end=end, freq="B", tz="UTC")


def align_with_availability(frames: dict[str, pd.Series]):
    values = pd.concat(frames, axis=1).sort_index()
    return values, values.notna()
