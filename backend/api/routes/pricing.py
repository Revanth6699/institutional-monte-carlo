from fastapi import APIRouter, HTTPException

from backend.api.schemas import AsianRequest, BarrierRequest, EuropeanRequest
from backend.pricing.asian_options import price_asian_mc
from backend.pricing.barrier_options import price_barrier_mc
from backend.pricing.european_options import price_european_mc
from backend.pricing.greeks import black_scholes_greeks, finite_difference_greeks

router = APIRouter(prefix="/pricing", tags=["pricing"])


@router.post("/european")
def european(req: EuropeanRequest):
    try:
        return {
            **price_european_mc(
                req.spot,
                req.strike,
                req.maturity,
                req.rate,
                req.volatility,
                req.option_type,
                req.dividend,
                req.paths,
                req.seed,
            ),
            "greeks": black_scholes_greeks(
                req.spot, req.strike, req.maturity, req.rate, req.volatility, req.option_type, req.dividend
            ),
        }
    except Exception as e:
        raise HTTPException(400, str(e))


@router.post("/asian")
def asian(req: AsianRequest):
    try:
        args = (
            req.strike,
            req.maturity,
            req.rate,
            req.volatility,
            req.option_type,
            req.dividend,
            req.paths,
            req.steps,
            req.seed,
        )
        base = price_asian_mc(req.spot, *args)
        base["greeks"] = finite_difference_greeks(lambda spot: price_asian_mc(spot, *args)["price"], req.spot)
        return base
    except Exception as e:
        raise HTTPException(400, str(e))


@router.post("/barrier")
def barrier(req: BarrierRequest):
    try:
        args = (
            req.strike,
            req.maturity,
            req.rate,
            req.volatility,
            req.barrier,
            req.option_type,
            req.barrier_type,
            req.dividend,
            req.paths,
            req.steps,
            req.seed,
            req.continuous,
        )
        base = price_barrier_mc(req.spot, *args)
        base["greeks"] = finite_difference_greeks(lambda spot: price_barrier_mc(spot, *args)["price"], req.spot)
        return base
    except Exception as e:
        raise HTTPException(400, str(e))
