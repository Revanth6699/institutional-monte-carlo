import numpy as np
from fastapi import APIRouter, HTTPException

from backend.api.schemas import (
    FactorStressRequest,
    HistoricalReplayRequest,
    MarketHistoricalReplayRequest,
    RiskRequest,
    StressRequest,
)
from backend.risk.drawdown import drawdown_statistics
from backend.risk.expected_shortfall import expected_shortfall
from backend.risk.factor_stress import factor_stress
from backend.risk.portfolio import portfolio_pnl, risk_contributions
from backend.risk.risk_attribution import full_risk_attribution
from backend.risk.stress_testing import apply_shocks, historical_replay
from backend.risk.var import historical_var, parametric_var

router = APIRouter(prefix="/risk", tags=["risk"])


@router.post("/portfolio")
def portfolio(req: RiskRequest):
    try:
        returns = np.asarray(req.returns, float)
        weights = np.asarray(req.weights, float)
        if (
            returns.ndim != 2
            or returns.shape[1] != len(weights)
            or len(returns) < 2
            or not np.isfinite(returns).all()
            or np.any(returns @ weights <= -1)
        ):
            raise ValueError("Provide finite synchronized returns, matching weights and valid compounded equity")
        pnl = portfolio_pnl(returns, weights, req.capital)
        losses = -pnl
        equity = req.capital * np.cumprod(1 + returns @ weights)
        return {
            "observations": len(pnl),
            "drawdown": drawdown_statistics(equity),
            "var_95": float(np.quantile(losses, 0.95)),
            "var_99": float(np.quantile(losses, 0.99)),
            "expected_shortfall_95": expected_shortfall(losses, 0.95),
            "expected_shortfall_99": expected_shortfall(losses, 0.99),
            "historical_var_95": historical_var(pnl / req.capital, 0.95),
            "parametric_var_95": parametric_var(pnl / req.capital, 0.95),
            "risk_contributions": risk_contributions(
                np.atleast_2d(np.cov(np.asarray(req.returns), rowvar=False)), req.weights
            ),
            "tail_risk_attribution": full_risk_attribution(req.returns, req.weights, 0.99),
            "pnl_sample": pnl[:100].tolist(),
        }
    except Exception as e:
        raise HTTPException(400, str(e))


@router.post("/stress")
def stress(req: StressRequest):
    try:
        return apply_shocks(req.prices, req.weights, req.shocks, req.capital)
    except Exception as e:
        raise HTTPException(400, str(e))


@router.post("/backtest")
def backtest(req: RiskRequest):
    from backend.risk.backtesting import rolling_historical_var_backtest

    try:
        return rolling_historical_var_backtest(req.returns, req.weights, 0.99, 250)
    except Exception as e:
        raise HTTPException(400, str(e))



@router.post("/stress/historical")
def historical_stress(req: HistoricalReplayRequest):
    try:
        return historical_replay(
            req.returns,
            req.weights,
            req.capital,
            req.horizon_days,
            req.dates,
        )
    except Exception as e:
        raise HTTPException(400, str(e))


@router.post("/stress/historical/from-market")
def historical_stress_from_market(req: MarketHistoricalReplayRequest):
    try:
        from backend.api.routes.data import STATE
        from backend.data.calendar import align_market_prices
        from backend.data.fx_conversion import usd_to_inr
        from backend.data.preprocessing import close_prices, log_returns
        from backend.data.source_registry import SOURCES
        from backend.data.validation import validate_market_data

        if len(req.assets) != len(req.weights):
            raise ValueError("Provide exactly one portfolio weight for each selected asset")
        if len(set(req.assets)) != len(req.assets):
            raise ValueError("Selected assets must be unique")
        if any(asset not in SOURCES for asset in req.assets):
            raise ValueError("Unknown asset in the selected market universe")
        if any(SOURCES[asset].kind in {"yield", "fx"} for asset in req.assets):
            raise ValueError("Select price assets only; yields and FX are supporting series")
        currencies = {SOURCES[asset].currency for asset in req.assets}
        if req.currency == "native" and len(currencies) > 1:
            raise ValueError("Native-currency assets differ; select INR for cross-currency replay")

        price_series = {}
        dataset_types = set()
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

        if len(dataset_types) > 1:
            raise ValueError("Historical and synthetic datasets cannot be mixed in one replay")
        aligned, availability = align_market_prices(price_series)
        returns = log_returns(aligned).dropna()
        if len(returns) < req.horizon_days:
            raise ValueError("Insufficient synchronized market observations for the selected replay horizon")
        simple_return_matrix = np.expm1(returns.to_numpy())
        result = historical_replay(
            simple_return_matrix,
            req.weights,
            req.capital,
            req.horizon_days,
            dates=[str(value) for value in returns.index],
        )
        result["assets"] = req.assets
        result["currency"] = req.currency
        result["calendar_convention"] = "outer_join_forward_fill_with_observation_mask"
        result["observed_rows_by_asset"] = availability.sum().astype(int).to_dict()
        result["forward_filled_rows_by_asset"] = (len(availability) - availability.sum()).astype(int).to_dict()
        result["return_start"] = str(returns.index.min())
        result["return_end"] = str(returns.index.max())
        return result
    except Exception as e:
        raise HTTPException(400, str(e))


@router.post("/stress/factors")
def multi_factor_stress(req: FactorStressRequest):
    try:
        return factor_stress(
            req.returns,
            req.weights,
            req.rate_durations,
            req.fx_betas,
            req.liquidity_haircuts,
            req.rate_shock_bps,
            req.fx_shock_decimal,
            req.volatility_multiplier,
            req.correlation_multiplier,
            req.capital,
            req.confidence_level,
        )
    except Exception as e:
        raise HTTPException(400, str(e))
