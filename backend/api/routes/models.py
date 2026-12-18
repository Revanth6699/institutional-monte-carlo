from typing import Any

import joblib
import numpy as np
from fastapi import APIRouter, HTTPException

from backend.api.schemas import (
    CopulaRequest,
    GARCHRequest,
    HMMRequest,
    RegimeInferenceRequest,
    SurrogateTrainingRequest,
)
from backend.config.settings import settings
from backend.ml_models.copula import fit_copula
from backend.ml_models.regime_hmm import RegimeHMM
from backend.ml_models.surrogate_pricer import Surrogate, financial_target_matrix
from backend.ml_models.vol_garch import fit_garch

router = APIRouter(prefix="/models", tags=["models"])
HMM_PATH = settings.artifact_dir / "models" / "regime_hmm.joblib"
HMM = RegimeHMM()
STATUS: dict[str, Any] = {"hmm": {"fitted": False}}
if HMM_PATH.exists():
    try:
        HMM = joblib.load(HMM_PATH)
        STATUS["hmm"] = HMM.status()
    except Exception:
        HMM = RegimeHMM()
        STATUS["hmm"] = {"fitted": False, "restore_error": "Saved HMM artifact could not be loaded"}

SURROGATE_PATH = settings.artifact_dir / "models" / "financial_surrogate.joblib"
SURROGATE = Surrogate()
SURROGATE_STATUS: dict[str, Any] = {"fitted": False}
if SURROGATE_PATH.exists():
    try:
        SURROGATE = joblib.load(SURROGATE_PATH)
        SURROGATE_STATUS = {
            "fitted": bool(SURROGATE.models),
            "feature_count": SURROGATE.feature_count,
            "target_names": list(SURROGATE.models),
            "artifact": str(SURROGATE_PATH),
        }
    except Exception:
        SURROGATE = Surrogate()
        SURROGATE_STATUS = {"fitted": False, "restore_error": "Saved surrogate artifact could not be loaded"}


@router.post("/regime/fit")
def fit_regime(req: HMMRequest):
    try:
        STATUS["hmm"] = HMM.fit(req.returns)
        HMM_PATH.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(HMM, HMM_PATH)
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


@router.post("/surrogate/train")
def train_surrogate(req: SurrogateTrainingRequest):
    global SURROGATE
    try:
        lower = np.asarray(req.lower_bounds, dtype=float)
        upper = np.asarray(req.upper_bounds, dtype=float)
        if not np.isfinite(lower).all() or not np.isfinite(upper).all() or np.any(upper <= lower):
            raise ValueError("Every finite upper bound must be greater than its lower bound")

        SURROGATE = Surrogate(seed=req.seed)
        target_names = [f"portfolio_cvar_{round(req.confidence_level * 100)}", "option_delta", "option_gamma"]
        result = SURROGATE.train(
            lower,
            upper,
            lambda samples: financial_target_matrix(samples, req.option_type, req.confidence_level),
            n_samples=req.n_samples,
            test_size=req.test_size,
            target_names=target_names,
        )
        SURROGATE_PATH.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(SURROGATE, SURROGATE_PATH)
        global SURROGATE_STATUS
        SURROGATE_STATUS = {
            "fitted": True,
            "feature_order": [
                "spot",
                "strike",
                "option_volatility",
                "risk_free_rate",
                "maturity_years",
                "portfolio_drift",
                "portfolio_volatility",
                "capital",
            ],
            "option_type": req.option_type,
            "confidence_level": req.confidence_level,
            "seed": req.seed,
            "artifact": str(SURROGATE_PATH),
            **result,
        }
        return SURROGATE_STATUS
    except Exception as e:
        raise HTTPException(400, str(e))


@router.get("/surrogate/status")
def surrogate_status():
    return SURROGATE_STATUS


@router.post("/surrogate/predict")
def predict_surrogate(features: list[float]):
    try:
        if not SURROGATE_STATUS.get("fitted"):
            raise ValueError("Train the financial surrogate before requesting predictions")
        if len(features) != 8:
            raise ValueError("Exactly eight features are required in the documented feature order")
        return SURROGATE.predict_with_latency(features)
    except Exception as e:
        raise HTTPException(400, str(e))
