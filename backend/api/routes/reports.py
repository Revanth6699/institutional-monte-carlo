import json
from typing import Any, Literal
from uuid import UUID

import numpy as np
from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict

from backend.api.routes.data import STATE
from backend.api.schemas import ResearchReportRequest
from backend.config.settings import settings
from backend.data.calendar import align_market_prices
from backend.data.preprocessing import close_prices, log_returns
from backend.data.source_registry import SOURCES
from backend.data.validation import validate_market_data
from backend.risk.drawdown import drawdown_statistics
from backend.risk.stress_testing import historical_replay
from backend.telemetry.reporting import build_report

router = APIRouter(prefix="/reports", tags=["reports"])


class ReportRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    payload: dict[str, Any]
    format: Literal["pdf", "csv", "json"] = "pdf"


def _simulation_summary(simulation_id: str | None):
    if not simulation_id:
        return {"included": False}
    try:
        UUID(simulation_id)
    except ValueError as exc:
        raise ValueError("simulation_id must be a valid simulation UUID") from exc
    path = settings.artifact_dir / "simulations" / f"{simulation_id}.json"
    if not path.exists():
        raise ValueError(f"Completed simulation artifact {simulation_id} was not found")
    result = json.loads(path.read_text())
    return {
        "included": True,
        "simulation_id": simulation_id,
        "model": result.get("model"),
        "paths": result.get("paths"),
        "horizon_days": result.get("horizon_days"),
        "mean_terminal": result.get("mean_terminal"),
        "terminal_quantiles": result.get("terminal_quantiles"),
        "mcse_terminal": result.get("mcse_terminal"),
        "execution_seconds": result.get("execution_seconds"),
        "paths_per_second": result.get("paths_per_second"),
    }


def _build_research_payload(req: ResearchReportRequest):
    if len(req.assets) != len(req.weights):
        raise ValueError("Provide exactly one portfolio weight for each selected asset")
    if len(set(req.assets)) != len(req.assets):
        raise ValueError("Selected assets must be unique")
    weights = np.asarray(req.weights, dtype=float)
    if not np.isfinite(weights).all():
        raise ValueError("Portfolio weights must be finite")
    if any(asset not in SOURCES for asset in req.assets):
        raise ValueError("Unknown asset in the selected market universe")
    if any(SOURCES[asset].kind in {"yield", "fx"} for asset in req.assets):
        raise ValueError("Select price assets only; yields and FX are supporting series")
    currencies = {SOURCES[asset].currency for asset in req.assets}
    if req.currency == "native" and len(currencies) > 1:
        raise ValueError("Native-currency assets differ; select INR for cross-currency reporting")

    from backend.data.fx_conversion import usd_to_inr

    price_series = {}
    dataset_types = set()
    data_sections = {}
    for asset in req.assets:
        frame = STATE.get(asset)
        if frame is None or "Close" not in frame:
            raise ValueError(f"Market data for {asset} has not been ingested")
        quality = validate_market_data(frame)
        if not quality["valid"]:
            raise ValueError(f"Market data for {asset} failed validation: {quality['issues']}")
        series = close_prices(frame).rename(asset)
        dataset_types.add(frame.attrs.get("dataset_type", "historical"))
        if req.currency == "INR" and SOURCES[asset].currency == "USD":
            fx_frame = STATE.get("USDINR")
            if fx_frame is None or "Close" not in fx_frame:
                raise ValueError("Ingest USD/INR before converting USD assets to INR")
            dataset_types.add(fx_frame.attrs.get("dataset_type", "historical"))
            series = usd_to_inr(series, close_prices(fx_frame))
        price_series[asset] = series
        data_sections[asset] = {
            "name": SOURCES[asset].name,
            "symbol": SOURCES[asset].symbol,
            "currency": SOURCES[asset].currency,
            "source": frame.attrs.get("source", "cached local dataset"),
            "observations": quality["rows"],
            "missing_by_column": quality["missing_by_column"],
            "warnings": quality["warnings"],
            "start": str(frame.index.min()),
            "end": str(frame.index.max()),
        }

    if len(dataset_types) > 1:
        raise ValueError("Historical and synthetic datasets cannot be mixed in one research report")
    aligned, availability = align_market_prices(price_series)
    returns = log_returns(aligned).dropna()
    if len(returns) < max(30, req.horizon_days):
        raise ValueError("Insufficient synchronized market observations for a research report")
    if returns.shape[1] != len(weights):
        raise ValueError("Portfolio weight dimensions do not match selected assets")

    matrix = np.expm1(returns.to_numpy(dtype=float))
    portfolio_returns = matrix @ weights
    if np.any(portfolio_returns <= -1):
        raise ValueError("Portfolio return produces invalid compounded equity")
    pnl = req.capital * portfolio_returns
    losses = -pnl
    var_95 = float(np.quantile(losses, 0.95))
    var_99 = float(np.quantile(losses, 0.99))
    equity = req.capital * np.cumprod(1.0 + portfolio_returns)
    es_95 = float(losses[losses >= var_95].mean())
    es_99 = float(losses[losses >= var_99].mean())

    calibration = {
        "assets": req.assets,
        "currency": req.currency,
        "observations": int(len(returns)),
        "return_start": str(returns.index.min()),
        "return_end": str(returns.index.max()),
        "annualized_log_drift": (returns.mean() * 252).to_dict(),
        "annualized_volatility": (returns.std(ddof=1) * np.sqrt(252)).to_dict(),
        "correlation_matrix": returns.corr().to_dict(),
        "calendar_convention": "outer_join_forward_fill_with_observation_mask",
        "observed_rows_by_asset": availability.sum().astype(int).to_dict(),
        "forward_filled_rows_by_asset": (len(availability) - availability.sum()).astype(int).to_dict(),
        "annualization_days": 252,
        "dt": 1 / 252,
    }
    portfolio_risk = {
        "capital": req.capital,
        "weights": dict(zip(req.assets, req.weights, strict=True)),
        "historical_var_95_loss": var_95,
        "historical_var_99_loss": var_99,
        "historical_expected_shortfall_95_loss": es_95,
        "historical_expected_shortfall_99_loss": es_99,
        "mean_daily_return": float(portfolio_returns.mean()),
        "daily_volatility": float(portfolio_returns.std(ddof=1)),
        "maximum_drawdown": drawdown_statistics(equity),
        "observations": int(len(portfolio_returns)),
    }
    stress = historical_replay(
        matrix,
        weights,
        req.capital,
        req.horizon_days,
        dates=[str(value) for value in returns.index],
    )
    macro = {}
    for key, column in (("DGS10", "ValueDecimal"), ("USDINR", "Close")):
        frame = STATE.get(key)
        if frame is not None and column in frame:
            values = frame[column].dropna()
            if not values.empty:
                macro[key] = {
                    "latest_date": str(values.index[-1]),
                    "latest_value": float(values.iloc[-1]),
                    "source": frame.attrs.get("source", "cached local dataset"),
                }

    from backend.api.routes.models import STATUS, SURROGATE_STATUS

    model_status = {
        "regime_hmm": STATUS["hmm"],
        "financial_surrogate": SURROGATE_STATUS,
    }
    return {
        "report_type": "institutional_monte_carlo_research_report",
        "generated_at_utc": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(),
        "methodology": {
            "historical_returns": "log returns on an outer-joined, forward-filled common valuation calendar",
            "annualization": "252 trading days",
            "time_step": "1/252",
            "risk_measure": "historical loss-positive VaR and Expected Shortfall",
            "synthetic_fallback": "not used; historical and synthetic datasets are never mixed",
        },
        "market_data": data_sections,
        "calibration": calibration,
        "portfolio_risk": portfolio_risk,
        "historical_stress_replay": stress,
        "macro_observations": macro,
        "model_status": model_status,
        "simulation": _simulation_summary(req.simulation_id),
    }


@router.post("/generate")
def generate(req: ReportRequest):
    try:
        body, mime = build_report(req.payload, req.format)
        ext = req.format
        return Response(
            content=body,
            media_type=mime,
            headers={"Content-Disposition": f"attachment; filename=quantitative-report.{ext}"},
        )
    except Exception as e:
        raise HTTPException(400, str(e))


@router.post("/research")
def generate_research_report(req: ResearchReportRequest):
    try:
        payload = _build_research_payload(req)
        body, mime = build_report(payload, req.format)
        return Response(
            content=body,
            media_type=mime,
            headers={"Content-Disposition": f"attachment; filename=institutional-monte-carlo-research.{req.format}"},
        )
    except Exception as e:
        raise HTTPException(400, str(e))
