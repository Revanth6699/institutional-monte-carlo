import pandas as pd
from backend.data.fx_conversion import usd_to_inr


def test_usd_to_inr_conversion():
    dates = pd.date_range("2024-01-01", periods=2)
    usd = pd.Series([10.0, 11.0], index=dates)
    fx = pd.Series([80.0, 81.0], index=dates)
    assert usd_to_inr(usd, fx).tolist() == [800.0, 891.0]
