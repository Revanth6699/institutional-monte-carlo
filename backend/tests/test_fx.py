import pandas as pd
from backend.data.fx_conversion import usd_to_inr


def test_usd_to_inr_conversion():
    dates = pd.date_range("2024-01-01", periods=2)
    usd = pd.Series([10.0, 11.0], index=dates)
    fx = pd.Series([80.0, 81.0], index=dates)
    assert usd_to_inr(usd, fx).tolist() == [800.0, 891.0]


def test_usd_to_inr_forward_fills_missing_fx_calendar_observations():
    price_dates = pd.to_datetime(["2024-01-01", "2024-01-02", "2024-01-03"])
    fx_dates = pd.to_datetime(["2024-01-01", "2024-01-03"])
    usd = pd.Series([10.0, 11.0, 12.0], index=price_dates)
    fx = pd.Series([80.0, 82.0], index=fx_dates)

    converted = usd_to_inr(usd, fx)

    assert converted.tolist() == [800.0, 880.0, 984.0]


def test_usd_to_inr_keeps_only_overlapping_price_and_fx_coverage():
    dates = pd.date_range("2024-01-01", periods=3)
    usd = pd.Series([10.0, 11.0, 12.0], index=dates)
    fx = pd.Series([80.0, 82.0], index=dates[1:])

    converted = usd_to_inr(usd, fx)

    assert pd.isna(converted.iloc[0])
    assert converted.iloc[1:].tolist() == [880.0, 984.0]
