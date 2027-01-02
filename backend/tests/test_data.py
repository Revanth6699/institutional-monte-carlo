import numpy as np
import pandas as pd
from backend.data.drift_monitor import drift_report
from backend.data.preprocessing import log_returns, simple_returns
from backend.data.synthetic_generator import estimate_student_t_df, generate_synthetic_market
from backend.data.validation import validate_market_data


def test_validation_and_returns():
    f = pd.DataFrame({"Close": [100, 101, 99]}, index=pd.date_range("2024-01-01", periods=3))
    assert validate_market_data(f)["valid"]
    assert len(log_returns(f.Close)) == 2


def test_open_above_high_is_invalid_ohlc():
    frame = pd.DataFrame({"Open": [111.0], "High": [110.0], "Low": [90.0], "Close": [100.0]})
    result = validate_market_data(frame)
    assert not result["valid"]
    assert "invalid_ohlc_relationship" in result["issues"]


def test_open_below_low_is_invalid_ohlc():
    frame = pd.DataFrame({"Open": [89.0], "High": [110.0], "Low": [90.0], "Close": [100.0]})
    result = validate_market_data(frame)
    assert not result["valid"]
    assert "invalid_ohlc_relationship" in result["issues"]


def test_open_at_high_or_low_is_valid_ohlc():
    frame = pd.DataFrame(
        {
            "Open": [110.0, 90.0],
            "High": [110.0, 110.0],
            "Low": [90.0, 90.0],
            "Close": [100.0, 100.0],
        }
    )
    assert validate_market_data(frame)["valid"]


def test_missing_price_observation_does_not_create_a_return_across_the_gap():
    prices = pd.Series([100.0, np.nan, 121.0], index=pd.date_range("2024-01-01", periods=3))
    assert len(log_returns(prices)) == 0


def test_duplicate_timestamps_are_reported_not_dropped():
    idx = pd.to_datetime(["2024-01-01", "2024-01-01"])
    frame = pd.DataFrame({"Close": [100, 101]}, index=idx)
    result = validate_market_data(frame)
    assert not result["valid"] and "duplicate_timestamps" in result["issues"] and result["rows"] == 2


def test_drift_reports_block_bootstrap():
    rng = np.random.default_rng(3)
    x = rng.normal(size=300)
    y = rng.normal(0.2, size=60)
    r = drift_report(x, y, bootstrap=30)
    assert "ks_pvalue_block_bootstrap" in r and r["bootstrap_replicates"] == 30


def test_synthetic_data_is_reproducible_and_labelled():
    a = generate_synthetic_market(100, ("A", "B"), seed=9)
    b = generate_synthetic_market(100, ("A", "B"), seed=9)
    assert a.equals(b) and a.attrs["dataset_type"] == "synthetic"


def test_student_t_df_calibration():
    rng = np.random.default_rng(1)
    result = estimate_student_t_df(rng.standard_t(6, 1000))
    assert 2 < result["degrees_of_freedom"] < 100


def test_outer_calendar_alignment_forward_fills_but_preserves_observation_mask():
    from backend.data.calendar import align_market_prices

    dates_a = pd.to_datetime(["2024-01-01", "2024-01-02", "2024-01-04"], utc=True)
    dates_b = pd.to_datetime(["2024-01-01", "2024-01-03", "2024-01-04"], utc=True)
    a = pd.Series([100.0, 101.0, 103.0], index=dates_a, name="A")
    b = pd.Series([200.0, 202.0, 204.0], index=dates_b, name="B")

    aligned, observed = align_market_prices({"A": a, "B": b})

    assert len(aligned) == 4
    assert aligned.loc[dates_b[1], "A"] == 101.0
    assert aligned.loc[dates_a[1], "B"] == 200.0
    assert not observed.loc[dates_b[1], "A"]
    assert not observed.loc[dates_a[1], "B"]
    assert observed.loc[dates_a[2], "A"] and observed.loc[dates_a[2], "B"]


def test_provider_missing_values_are_warnings_but_infinities_are_invalid():
    missing = pd.DataFrame({"Value": [10.0, np.nan]})
    missing_result = validate_market_data(missing)
    assert missing_result["valid"]
    assert "missing_values_present" in missing_result["warnings"]

    infinite = pd.DataFrame({"Value": [10.0, np.inf]})
    infinite_result = validate_market_data(infinite)
    assert not infinite_result["valid"]
    assert "infinite_values" in infinite_result["issues"]


def test_simple_returns_are_converted_from_log_returns_for_pnl():
    prices = pd.Series([100.0, 110.0, 99.0])
    result = simple_returns(prices)
    assert np.allclose(result.to_numpy(), [0.1, -0.1])
