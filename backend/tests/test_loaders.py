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
