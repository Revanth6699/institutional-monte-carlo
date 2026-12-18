from fastapi import APIRouter, HTTPException

from backend.api.schemas import CopulaRequest, GARCHRequest, HMMRequest, RegimeInferenceRequest
from backend.ml_models.copula import fit_copula
from backend.ml_models.regime_hmm import RegimeHMM
from backend.ml_models.vol_garch import fit_garch

router = APIRouter(prefix="/models", tags=["models"])
HMM = RegimeHMM()
STATUS = {"hmm": {"fitted": False}}


@router.post("/regime/fit")
def fit_regime(req: HMMRequest):
    try:
        STATUS["hmm"] = HMM.fit(req.returns)
        return STATUS["hmm"]
    except Exception as e:
        raise HTTPException(400, str(e))


@router.get("/regime/status")
def regime_status():
    return STATUS["hmm"]


@router.post("/garch/fit")
def garch(req: GARCHRequest):
    try:
        return fit_garch(req.returns, req.distribution)
    except Exception as e:
        raise HTTPException(400, str(e))


@router.post("/regime/infer")
def infer_regime(req: RegimeInferenceRequest):
    try:
        probabilities = HMM.filtered_probabilities(req.returns)
        return {
            "filtered_probabilities": probabilities.tolist(),
            "latest_probabilities": probabilities[-1].tolist(),
            "states": "ascending volatility order",
        }
    except Exception as e:
        raise HTTPException(400, str(e))


@router.post("/copula/fit")
def copula(req: CopulaRequest):
    try:
        return fit_copula(req.returns, req.kind, req.degrees_of_freedom)
    except Exception as e:
        raise HTTPException(400, str(e))
