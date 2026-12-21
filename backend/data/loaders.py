from __future__ import annotations

import io
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pandas as pd
import requests

from .source_registry import SOURCES


def _get(url: str, timeout: float = 25.0, attempts: int = 3) -> bytes:
    last = None
    for i in range(attempts):
        try:
            r = requests.get(url, timeout=timeout, headers={"User-Agent": "institutional-monte-carlo/1.0"})
            r.raise_for_status()
            if not r.content:
                raise ValueError("Provider returned an empty response")
            return r.content
        except Exception as exc:
            last = exc
            if i + 1 < attempts:
                time.sleep(0.5 * (2**i))
    raise RuntimeError(f"Download failed after {attempts} attempts: {last}")


def _yahoo_chart(payload: bytes) -> pd.DataFrame:
    obj = json.loads(payload)
    result = obj["chart"]["result"][0]
    granularity = result.get("meta", {}).get("dataGranularity")
    if granularity != "1d":
        raise ValueError(
            f"Yahoo returned {granularity!r} data; expected daily ('1d')"
        )

    q = result["indicators"]["quote"][0]
    exchange_timezone = result.get("meta", {}).get("exchangeTimezoneName", "UTC")
    local_dates = (
        pd.to_datetime(result["timestamp"], unit="s", utc=True)
        .tz_convert(exchange_timezone)
        .normalize()
        .tz_localize(None)
    )
    valuation_dates = local_dates.tz_localize("UTC")
    frame = pd.DataFrame(q, index=valuation_dates)
    frame.index.name = "Date"
    adj = result.get("indicators", {}).get("adjclose", [{}])[0].get("adjclose")
    if adj is not None:
        frame["adjclose"] = adj
    frame = frame.rename(
        columns={
            "open": "Open",
            "high": "High",
            "low": "Low",
            "close": "Close",
            "volume": "Volume",
            "adjclose": "Adj Close",
        }
    )
    provider_rows = len(frame)
    empty_price_bar = frame[["Open", "High", "Low", "Close"]].isna().all(axis=1)
    empty_dates = frame.index[empty_price_bar]
    frame = frame.loc[~empty_price_bar].copy()
    frame.attrs["frequency"] = "daily"
    frame.attrs["provider_rows"] = provider_rows
    frame.attrs["provider_empty_rows_excluded"] = int(empty_price_bar.sum())
    frame.attrs["provider_empty_row_dates"] = [date.strftime("%Y-%m-%d") for date in empty_dates]
    return frame


def _local_csv_frequency(index: pd.DatetimeIndex) -> str:
    if len(index) < 3:
        return "unknown"
    inferred = pd.infer_freq(index.sort_values())
    if inferred is None:
        return "unknown"
    if inferred in {"D", "B", "C"}:
        return "daily"
    if inferred.startswith(("W",)):
        return "weekly"
    if inferred.startswith(("M", "ME", "MS", "BM", "BME", "BMS")):
        return "monthly"
    if inferred.startswith(("Q", "QE", "QS", "BQ", "BQE", "BQS")):
        return "quarterly"
    if inferred.startswith(("A", "Y", "YE", "YS", "BA", "BY")):
        return "annual"
    return inferred


def _parse_payload(raw: bytes, source, url: str) -> tuple[pd.DataFrame, str]:
    if source.kind == "yield":
        frame = pd.read_csv(io.BytesIO(raw), na_values=[".", ""])
        if len(frame.columns) < 2:
            raise ValueError("Yield provider returned a CSV without date and value columns")
        frame = frame.rename(columns={frame.columns[0]: "Date", frame.columns[1]: "Value"})
        frame["ValueDecimal"] = pd.to_numeric(frame["Value"], errors="coerce") / 100
        return frame, "daily"

    if source.kind == "fx":
        frame = pd.read_csv(io.BytesIO(raw), na_values=[".", ""], encoding="utf-8-sig")
        if len(frame.columns) != 2:
            raise ValueError(
                "FX reference-rate provider must return exactly one date column and one rate column; "
                f"received {list(frame.columns)!r}"
            )
        frame = frame.rename(columns={frame.columns[0]: "Date", frame.columns[1]: "Close"})
        frame["Close"] = pd.to_numeric(frame["Close"], errors="coerce")
        return frame, "daily"

    if b'"chart"' in raw[:100] or b"chart" in raw[:300]:
        frame = _yahoo_chart(raw)
        return frame, "daily"

    preview = raw[:240].decode("utf-8", errors="replace").strip()
    lowered = preview.lower()
    if lowered.startswith(("no data", "error", "access denied", "get your apikey")):
        raise ValueError(f"Provider returned a non-data response: {preview!r}")
    frame = pd.read_csv(io.BytesIO(raw), parse_dates=[0], encoding="utf-8-sig")
    frame.columns = [str(column).strip().lstrip("\ufeff") for column in frame.columns]
    canonical = {str(column).strip().lower(): column for column in frame.columns}
    for expected in ("Open", "High", "Low", "Close", "Volume"):
        actual = canonical.get(expected.lower())
        if actual is not None and actual != expected:
            frame = frame.rename(columns={actual: expected})
    query = parse_qs(urlparse(url).query)
    frequency = "daily" if query.get("i") == ["d"] else "unknown"
    return frame, frequency


def load_asset(
    asset_id: str, output_dir: Path, local_csv: Path | None = None, timeout: float = 25.0
) -> tuple[pd.DataFrame, dict]:
    if asset_id not in SOURCES:
        raise KeyError(f"Unknown asset: {asset_id}")
    source = SOURCES[asset_id]
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    if local_csv:
        raw = Path(local_csv).read_bytes()
        frame = pd.read_csv(io.BytesIO(raw), parse_dates=[0])
        frame = frame.rename(columns={c: c.title() for c in frame.columns})
        provenance = "local_csv"
        frequency = "unknown"
    else:
        candidates = [(source.primary_url, "primary")]
        if source.fallback_url:
            candidates.append((source.fallback_url, "fallback"))

        errors = []
        frame = None
        raw = b""
        provenance = ""
        frequency = "unknown"

        for url, provider in candidates:
            try:
                candidate_raw = _get(url, timeout)
                candidate_frame, candidate_frequency = _parse_payload(
                    candidate_raw, source, url
                )
                candidate_columns = {str(column).strip().lower() for column in candidate_frame.columns}
                required_column = "valuedecimal" if source.kind == "yield" else "close"
                if required_column not in candidate_columns:
                    preview = candidate_raw[:240].decode("utf-8", errors="replace").strip()
                    raise ValueError(
                        f"Provider response is missing {required_column!r}; "
                        f"columns={list(candidate_frame.columns)!r}; response={preview!r}"
                    )
                raw = candidate_raw
                frame = candidate_frame
                provenance = url
                frequency = candidate_frequency
                break
            except Exception as exc:
                errors.append(f"{provider} ({url}): {exc}")
                # Keep a copy of a downloaded Yahoo response rejected during parsing.
                if "candidate_raw" in locals() and candidate_raw and "query1.finance.yahoo.com" in url:
                    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
                    rejected_path = output_dir / f"{asset_id.lower()}_{stamp}_rejected_raw.json"
                    rejected_path.write_bytes(candidate_raw)
                candidate_raw = b""

        if frame is None:
            raise RuntimeError(
                f"Unable to load {asset_id} from configured providers: "
                + " | ".join(errors)
            )

    if "Date" in frame.columns:
        frame = frame.set_index("Date")
    frame.index = pd.to_datetime(frame.index, utc=True, errors="coerce")
    valid_timestamps = pd.notna(frame.index)
    invalid_timestamp_rows = int((~valid_timestamps).sum())
    frame = frame.loc[valid_timestamps].sort_index()
    for c in frame.columns:
        frame[c] = pd.to_numeric(frame[c], errors="coerce")
    if source.kind != "yield" and "Close" not in frame:
        raise ValueError("Downloaded file has no Close column")

    if local_csv:
        frequency = _local_csv_frequency(frame.index)

    metadata = {
        "asset": asset_id,
        "name": source.name,
        "currency": source.currency,
        "source": provenance,
        "retrieved_at": datetime.now(timezone.utc).isoformat(),
        "rows": len(frame),
        "provider_rows": int(frame.attrs.get("provider_rows", len(frame))),
        "provider_empty_rows_excluded": int(frame.attrs.get("provider_empty_rows_excluded", 0)),
        "provider_empty_row_dates": list(frame.attrs.get("provider_empty_row_dates", [])),
        "start": str(frame.index.min()) if len(frame) else None,
        "end": str(frame.index.max()) if len(frame) else None,
        "frequency": frequency,
        "invalid_timestamp_rows": invalid_timestamp_rows,
    }
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    extension = "json" if "query1.finance.yahoo.com" in provenance else "csv"
    raw_path = output_dir / f"{asset_id.lower()}_{stamp}_raw.{extension}"
    raw_path.write_bytes(raw)
    metadata_path = raw_path.with_suffix(".metadata.json")
    metadata_path.write_text(json.dumps(metadata, indent=2, default=str))
    metadata["dataset_type"] = "historical"
    frame.attrs.update(metadata)
    return frame, metadata
