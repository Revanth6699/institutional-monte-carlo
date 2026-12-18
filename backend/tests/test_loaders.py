from pathlib import Path

from backend.data.loaders import load_asset


def test_local_csv_import_preserves_raw_source(tmp_path: Path):
    source = tmp_path / "input.csv"
    source.write_text(
        "Date,Open,High,Low,Close,Volume\n2024-01-01,99,101,98,100,1000\n2024-01-02,100,102,99,101,1200\n"
    )
    frame, meta = load_asset("SP500", tmp_path / "raw", source)
    assert len(frame) == 2 and frame["Close"].iloc[-1] == 101 and meta["source"] == "local_csv"
    assert len(list((tmp_path / "raw").glob("*_raw.csv"))) == 1


def test_yahoo_daily_bars_use_exchange_local_calendar_date():
    import json

    import pandas as pd

    from backend.data.loaders import _yahoo_chart

    timestamps = [
        int(pd.Timestamp("2024-01-02 00:00:00", tz="Asia/Kolkata").timestamp()),
        int(pd.Timestamp("2024-01-03 00:00:00", tz="Asia/Kolkata").timestamp()),
    ]
    payload = {
        "chart": {
            "result": [
                {
                    "meta": {"exchangeTimezoneName": "Asia/Kolkata"},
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

    frame = _yahoo_chart(json.dumps(payload).encode())

    assert frame.index.tolist() == list(pd.to_datetime(["2024-01-02", "2024-01-03"], utc=True))
