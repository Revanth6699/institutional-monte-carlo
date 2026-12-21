from pathlib import Path

import pandas as pd
from fastapi import APIRouter, File, HTTPException, Query, UploadFile

from backend.api.schemas import IngestRequest
from backend.config.settings import settings
from backend.data.calendar import align_market_prices
from backend.data.loaders import load_asset
from backend.data.preprocessing import close_prices, log_returns, serialize_parquet
from backend.data.source_registry import SOURCES, list_assets
from backend.data.validation import validate_market_data

router = APIRouter(prefix="/data", tags=["data"])
STATE = {}


def _restore_cached_state():
    processed = settings.data_dir / "processed"
    if not processed.exists():
        return
    import json

    for asset in list_assets():
        key = asset["id"]
        path = processed / f"{key.lower()}_market_data.parquet"
        if path.exists():
            try:
                frame = pd.read_parquet(path)
                sidecar = Path(str(path) + ".metadata.json")
                if sidecar.exists():
                    frame.attrs.update(json.loads(sidecar.read_text()))
                STATE[key] = frame
            except Exception as exc:
                import logging

                logging.getLogger(__name__).warning("Could not restore cached dataset %s: %s", key, exc)


def _persist_collection():
    if not STATE:
        return
    processed = settings.data_dir / "processed"
    processed.mkdir(parents=True, exist_ok=True)
    groups: dict[str, dict[str, pd.DataFrame]] = {
        "historical": {},
        "synthetic": {},
    }

    for key, frame in STATE.items():
        if not validate_market_data(frame)["valid"] or not frame.index.is_unique:
            continue
        dataset_type = frame.attrs.get("dataset_type", "historical")
        groups["synthetic" if dataset_type == "synthetic" else "historical"][key] = frame
    mixed = bool(groups["historical"] and groups["synthetic"])
    if mixed:
        for name in [
            "raw_market_data.parquet",
            "market_data.parquet",
            "returns.parquet",
            "aligned_market_data.parquet",
        ]:
            target = processed / name
            if target.exists():
                target.unlink()
    for kind, frames in groups.items():
        if not frames:
            continue
        suffix = f"_{kind}" if mixed else ""
        raw_frames = {key: frame.add_prefix(f"{key}__") for key, frame in frames.items()}
        raw = pd.concat(raw_frames.values(), axis=1, join="outer").sort_index()
        raw_meta = {
            "schema_version": "1.0",
            "kind": "raw_provider_observations",
            "dataset_type": kind,
            "assets": list(frames),
        }
        serialize_parquet(raw, processed / f"raw_market_data{suffix}.parquet", raw_meta)
        price_frames = {
            key: close_prices(frame).rename(key)
            for key, frame in frames.items()
            if "Close" in frame and validate_market_data(frame)["valid"]
        }
        if not price_frames:
            continue
        prices = pd.concat(price_frames.values(), axis=1, join="outer").sort_index()
        meta = {
            "schema_version": "1.0",
            "kind": "outer_aligned_market_prices",
            "dataset_type": kind,
            "assets": list(price_frames),
        }
        serialize_parquet(prices, processed / f"market_data{suffix}.parquet", meta)
        valuation_prices, availability = align_market_prices({key: prices[key] for key in prices.columns})
        returns = log_returns(valuation_prices)
        serialize_parquet(
            returns,
            processed / f"returns{suffix}.parquet",
            meta | {"kind": "common_calendar_log_returns_with_forward_fill"},
        )
        aligned = valuation_prices.copy()
        for key in prices.columns:
            aligned[f"{key}__available"] = availability[key]
        serialize_parquet(
            aligned,
            processed / f"aligned_market_data{suffix}.parquet",
            meta | {"kind": "outer_calendar_alignment_with_availability"},
        )


_restore_cached_state()


@router.get("/assets")
def assets():
    return {"assets": list_assets()}


@router.post("/ingest")
def ingest(req: IngestRequest):
    try:
        if req.asset_id not in SOURCES:
            raise HTTPException(404, "Unknown asset identifier")
        local_path = None
        if req.local_csv:
            import_path = Path(req.local_csv).resolve()
            allowed = (settings.data_dir / "imports").resolve()
            if allowed not in import_path.parents:
                raise ValueError("Local CSV imports must be placed under backend/storage/imports")
            local_path = import_path
        try:
            frame, meta = load_asset(
                req.asset_id, settings.data_dir / "raw", local_path, settings.request_timeout_seconds
            )
        except Exception:
            if req.local_csv is not None or not settings.allow_synthetic_fallback:
                raise
            from backend.data.synthetic_generator import generate_synthetic_market

            frame = generate_synthetic_market(n=1500, assets=(req.asset_id,), seed=2026).rename(
                columns={req.asset_id: "Close"}
            )
            meta = {
                "asset": req.asset_id,
                "dataset_type": "synthetic",
                "source": "explicitly enabled synthetic fallback",
                "seed": 2026,
                "rows": len(frame),
                "start": str(frame.index.min()),
                "end": str(frame.index.max()),
            }
            frame.attrs.update(meta)
        quality = validate_market_data(frame)
        if meta.get("invalid_timestamp_rows", 0):
            quality["warnings"].append(f"invalid_timestamp_rows:{meta['invalid_timestamp_rows']}")
        if meta.get("provider_empty_rows_excluded", 0):
            quality["warnings"].append(
                f"provider_empty_rows_excluded:{meta['provider_empty_rows_excluded']}"
            )
        STATE[req.asset_id] = frame
        serialize_parquet(frame, settings.data_dir / "processed" / f"{req.asset_id.lower()}_market_data.parquet", meta)
        if "Close" in frame and quality["valid"]:
            rets = log_returns(close_prices(frame))
            serialize_parquet(
                rets.to_frame("log_return"),
                settings.data_dir / "processed" / f"{req.asset_id.lower()}_returns.parquet",
                meta,
            )
        if quality["valid"]:
            _persist_collection()
        return {"metadata": meta, "quality": quality}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(400, str(e))


@router.get("/quality")
def quality():
    results = {}
    for key, frame in STATE.items():
        result = validate_market_data(frame)
        invalid_timestamps = frame.attrs.get("invalid_timestamp_rows", 0)
        if invalid_timestamps:
            result["warnings"].append(f"invalid_timestamp_rows:{invalid_timestamps}")
        excluded_empty_rows = frame.attrs.get("provider_empty_rows_excluded", 0)
        if excluded_empty_rows:
            result["warnings"].append(f"provider_empty_rows_excluded:{excluded_empty_rows}")
        results[key] = result
    return results


@router.get("/drift")
def drift():
    from backend.data.drift_monitor import drift_report

    out = {}
    for k, v in STATE.items():
        if "Close" in v:
            r = log_returns(close_prices(v)).to_numpy()
            if len(r) >= 100:
                out[k] = drift_report(r[:-60], r[-60:])
    return out


@router.get("/analytics")
def market_analytics(assets: list[str] = Query(...), currency: str = "native"):
    import numpy as np

    from backend.data.preprocessing import close_prices, log_returns

    if not assets:
        raise HTTPException(422, "Select at least one price asset")
    if currency not in {"native", "INR"}:
        raise HTTPException(422, "currency must be native or INR")
    if any(asset not in SOURCES for asset in assets):
        raise HTTPException(404, "Unknown asset identifier")
    if any(SOURCES[asset].kind in {"yield", "fx"} for asset in assets):
        raise HTTPException(422, "Select price assets only; yields and FX conversion series are supporting data")
    if currency == "native" and len({SOURCES[asset].currency for asset in assets}) > 1:
        raise HTTPException(
            422, "Native-currency assets differ. Select INR to convert USD assets before calculating returns."
        )
    from backend.data.fx_conversion import usd_to_inr

    frames = {}
    prices = []
    dataset_types = set()
    for asset in assets:
        frame = STATE.get(asset)
        if frame is None or "Close" not in frame:
            raise HTTPException(409, f"Asset {asset} has not been ingested as a price series")
        if not validate_market_data(frame)["valid"]:
            raise HTTPException(422, f"Asset {asset} failed data quality validation")
        dataset_types.add(frame.attrs.get("dataset_type", "historical"))
        series = close_prices(frame).rename(asset)
        if currency == "INR" and SOURCES[asset].currency == "USD":
            fx_frame = STATE.get("USDINR")
            if fx_frame is None or "Close" not in fx_frame:
                raise HTTPException(409, "Ingest USD/INR before converting USD assets to INR")
            dataset_types.add(fx_frame.attrs.get("dataset_type", "historical"))
            series = usd_to_inr(series, close_prices(fx_frame))
        frames[asset] = series
        latest = series.dropna()
        if latest.empty:
            raise HTTPException(422, f"Asset {asset} has no valid latest price")
        prices.append(float(latest.iloc[-1]))
    if len(dataset_types) > 1:
        raise HTTPException(409, "Historical and synthetic datasets cannot be combined in one model calibration")
    aligned, availability = align_market_prices(frames)
    rets = log_returns(aligned).dropna()
    if len(rets) < 30:
        raise HTTPException(422, "At least 30 synchronized return observations are required")
    return {
        "assets": assets,
        "latest_prices": prices,
        "drift_annualized": (rets.mean() * 252).tolist(),
        "volatility_annualized": (rets.std(ddof=1) * np.sqrt(252)).tolist(),
        "correlation": rets.corr().to_numpy().tolist(),
        "observations": len(rets),
        "calendar_convention": "outer_join_forward_fill_with_observation_mask",
        "observed_rows_by_asset": availability.sum().astype(int).to_dict(),
        "forward_filled_rows_by_asset": (len(availability) - availability.sum()).astype(int).to_dict(),
        "start": str(rets.index.min()),
        "end": str(rets.index.max()),
        "historical_returns": rets.tail(1500).to_numpy().tolist(),
        "historical_simple_returns": np.expm1(rets.tail(1500)).to_numpy().tolist(),
        "measure": "historical physical-measure estimates",
        "currency": currency,
        "currency_convention": "USD-denominated prices multiplied by INR per USD before return calculation when currency=INR",
    }


@router.post("/upload/{asset_id}")
async def upload_csv(asset_id: str, file: UploadFile = File(...)):
    if asset_id not in SOURCES:
        raise HTTPException(404, "Unknown asset identifier")
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(400, "Upload a CSV file")
    imports = settings.data_dir / "imports"
    imports.mkdir(parents=True, exist_ok=True)
    safe_name = f"{asset_id.lower()}_uploaded.csv"
    path = imports / safe_name
    content = await file.read()
    if len(content) > 50 * 1024 * 1024:
        raise HTTPException(413, "CSV exceeds 50 MB limit")
    path.write_bytes(content)
    return ingest(IngestRequest(asset_id=asset_id, local_csv=str(path)))


@router.get("/series/{asset_id}")
def market_series(asset_id: str, limit: int = 500):
    frame = STATE.get(asset_id)
    if frame is None:
        raise HTTPException(404, "Asset has not been ingested")
    column = (
        "Close"
        if "Close" in frame
        else ("ValueDecimal" if "ValueDecimal" in frame else ("Value" if "Value" in frame else None))
    )
    if column is None:
        raise HTTPException(422, "No displayable price or yield column")
    series = frame[column].dropna().tail(min(max(limit, 1), 2000))
    return {
        "asset": asset_id,
        "column": column,
        "observations": [{"date": str(idx), "value": float(value)} for idx, value in series.items()],
        "source": frame.attrs.get("source", "cached local dataset"),
    }
