from pathlib import Path

import pytest
from backend.data.loaders import load_asset


def test_local_csv_import_preserves_raw_source(tmp_path: Path):
    source = tmp_path / "input.csv"
    source.write_text(
        "Date,Open,High,Low,Close,Volume\n2024-01-01,99,101,98,100,1000\n2024-01-02,100,102,99,101,1200\n"
    )
    frame, meta = load_asset("SP500", tmp_path / "raw", source)
    assert len(frame) == 2 and frame["Close"].iloc[-1] == 101 and meta["source"] == "local_csv"
    assert meta["frequency"] == "unknown"
    assert len(list((tmp_path / "raw").glob("*_raw.csv"))) == 1


def _yahoo_payload(granularity: str = "1d") -> bytes:
    import json

    import pandas as pd

    timestamps = [
        int(pd.Timestamp("2024-01-02 00:00:00", tz="Asia/Kolkata").timestamp()),
        int(pd.Timestamp("2024-01-03 00:00:00", tz="Asia/Kolkata").timestamp()),
    ]
    payload = {
        "chart": {
            "result": [
                {
                    "meta": {
                        "exchangeTimezoneName": "Asia/Kolkata",
                        "dataGranularity": granularity,
                    },
                    "timestamp": timestamps,
                    "indicators": {
                        "quote": [
                            {
                                "open": [100.0, 101.0],
                                "high": [102.0, 103.0],
                                "low": [99.0, 100.0],
                                "close": [101.0, 102.0],
                                "volume": [1000, 1100],
                            }
                        ],
                        "adjclose": [{"adjclose": [101.0, 102.0]}],
                    },
                }
            ],
            "error": None,
        }
    }
    return json.dumps(payload).encode()


def test_yahoo_daily_bars_use_exchange_local_calendar_date():
    import pandas as pd
    from backend.data.loaders import _yahoo_chart

    frame = _yahoo_chart(_yahoo_payload())
    assert frame.index.tolist() == list(
        pd.to_datetime(["2024-01-02", "2024-01-03"], utc=True)
    )
    assert frame.attrs["frequency"] == "daily"


def _yahoo_payload_with_empty_bar() -> bytes:
    import json

    import pandas as pd

    payload = json.loads(_yahoo_payload())
    result = payload["chart"]["result"][0]
    result["timestamp"].append(
        int(pd.Timestamp("2024-01-04 00:00:00", tz="Asia/Kolkata").timestamp())
    )
    quote = result["indicators"]["quote"][0]
    for values in quote.values():
        values.append(None)
    result["indicators"]["adjclose"][0]["adjclose"].append(None)
    return json.dumps(payload).encode()


def test_yahoo_empty_price_bars_are_excluded_and_audited(monkeypatch, tmp_path: Path):
    import json

    import pandas as pd
    from backend.data import loaders

    payload = _yahoo_payload_with_empty_bar()
    monkeypatch.setattr(loaders, "_get", lambda url, timeout: payload)

    frame, meta = load_asset("NIFTY50", tmp_path / "raw")

    assert len(frame) == 2
    assert meta["rows"] == 2
    assert meta["provider_rows"] == 3
    assert meta["provider_empty_rows_excluded"] == 1
    assert meta["provider_empty_row_dates"] == ["2024-01-04"]
    assert frame.index.tolist() == list(
        pd.to_datetime(["2024-01-02", "2024-01-03"], utc=True)
    )

    raw_files = list((tmp_path / "raw").glob("*_raw.json"))
    assert len(raw_files) == 1
    assert json.loads(raw_files[0].read_text()) == json.loads(payload)


def test_yahoo_monthly_response_is_rejected():
    from backend.data.loaders import _yahoo_chart

    with pytest.raises(ValueError, match="expected daily"):
        _yahoo_chart(_yahoo_payload("1mo"))


def test_monthly_yahoo_response_uses_stooq_fallback(monkeypatch, tmp_path: Path):
    from backend.data import loaders

    fallback_csv = (
        b"Date,Open,High,Low,Close,Volume\n"
        b"2024-01-02,100,102,99,101,1000\n"
        b"2024-01-03,101,103,100,102,1100\n"
    )
    responses = iter([_yahoo_payload("1mo"), fallback_csv])
    monkeypatch.setattr(loaders, "_get", lambda url, timeout: next(responses))

    frame, meta = load_asset("SP500", tmp_path / "raw")

    assert len(frame) == 2
    assert meta["source"].startswith("https://stooq.com/")
    assert meta["frequency"] == "daily"
    assert len(list((tmp_path / "raw").glob("*_rejected_raw.json"))) == 1


def test_provider_failures_report_primary_and_fallback(monkeypatch, tmp_path: Path):
    from backend.data import loaders

    def fail(url, timeout):
        raise RuntimeError("provider unavailable")

    monkeypatch.setattr(loaders, "_get", fail)
    with pytest.raises(RuntimeError, match="primary.*fallback"):
        load_asset("SP500", tmp_path / "raw")


def test_stooq_csv_normalizes_lowercase_ohlcv_columns():
    from backend.data.loaders import _parse_payload
    from backend.data.source_registry import SOURCES

    raw = (
        b"Date,open,high,low,close,volume\n"
        b"2024-01-02,100,102,99,101,1000\n"
    )
    frame, frequency = _parse_payload(
        raw, SOURCES["SP500"], "https://stooq.com/q/d/l/?s=%5Espx&i=d"
    )

    assert {"Open", "High", "Low", "Close", "Volume"}.issubset(frame.columns)
    assert frequency == "daily"


def test_stooq_no_data_response_is_rejected():
    from backend.data.loaders import _parse_payload
    from backend.data.source_registry import SOURCES

    with pytest.raises(ValueError, match="non-data response"):
        _parse_payload(
            b"No data",
            SOURCES["SP500"],
            "https://stooq.com/q/d/l/?s=%5Espx&i=d",
        )


def test_fred_fx_series_is_normalized_to_close_only():
    from backend.data.loaders import _parse_payload
    from backend.data.source_registry import SOURCES

    raw = (
        b"observation_date,DEXINUS\n"
        b"2024-01-02,83.12\n"
        b"2024-01-03,.\n"
        b"2024-01-04,83.25\n"
    )
    frame, frequency = _parse_payload(
        raw, SOURCES["USDINR"], SOURCES["USDINR"].primary_url
    )

    assert frame["Close"].iloc[0] == 83.12
    assert frame["Close"].isna().iloc[1]
    assert frame["Close"].iloc[2] == 83.25
    assert frequency == "daily"


def test_fx_mirror_fallback_preserves_close_only_series(monkeypatch, tmp_path: Path):
    from backend.data import loaders
    from backend.data.source_registry import SOURCES

    raw = b"date,usd_inr\n2024-01-02,83.12\n2024-01-03,83.25\n"
    responses = iter([RuntimeError("FRED unavailable"), raw])

    def fake_get(url, timeout):
        value = next(responses)
        if isinstance(value, Exception):
            raise value
        return value

    monkeypatch.setattr(loaders, "_get", fake_get)
    frame, meta = load_asset("USDINR", tmp_path / "raw")

    assert frame["Close"].tolist() == [83.12, 83.25]
    assert list(frame.columns) == ["Close"]
    assert meta["source"] == SOURCES["USDINR"].fallback_url
    assert meta["frequency"] == "daily"


def test_dgs10_mirror_csv_parses_as_decimal_yield():
    from backend.data.loaders import _parse_payload
    from backend.data.source_registry import SOURCES

    raw = b"date,dgs10\n2024-01-02,4.10\n2024-01-03,4.05\n"
    frame, frequency = _parse_payload(
        raw, SOURCES["DGS10"], SOURCES["DGS10"].primary_url
    )

    assert frame["ValueDecimal"].tolist() == pytest.approx([0.041, 0.0405])
    assert frequency == "daily"
