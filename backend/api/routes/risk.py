import numpy as np
from fastapi import APIRouter, HTTPException

from backend.api.schemas import HistoricalReplayRequest, RiskRequest, StressRequest
from backend.risk.drawdown import drawdown_statistics
from backend.risk.expected_shortfall import expected_shortfall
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
