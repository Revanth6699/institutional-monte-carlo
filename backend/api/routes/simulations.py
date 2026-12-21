import json
import time

import joblib
from uuid import uuid4

import numpy as np
from fastapi import APIRouter, HTTPException

from backend.api.dependencies import JOBS, executor
from backend.api.schemas import SimulationRequest
from backend.config.settings import settings
from backend.engine.streaming import (
    streaming_bootstrap,
    streaming_gbm,
    streaming_merton,
    streaming_regime_switching,
    streaming_student_t,
)

router = APIRouter(prefix="/simulations", tags=["simulations"])
HMM_PATH = settings.artifact_dir / "models" / "regime_hmm.joblib"


def _resolve_regime_parameters(req):
    supplied = [
        req.regime_state_drifts,
        req.regime_state_covariances,
        req.regime_transition_matrix,
        req.regime_initial_probabilities,
    ]
    if all(value is not None for value in supplied):
        return {
            "regime_state_drifts": req.regime_state_drifts,
            "regime_state_covariances": req.regime_state_covariances,
            "regime_transition_matrix": req.regime_transition_matrix,
            "regime_initial_probabilities": req.regime_initial_probabilities,
        }
    if any(value is not None for value in supplied):
        raise ValueError("Provide all regime parameters or omit them to use the fitted HMM")

    if not HMM_PATH.exists():
        raise ValueError("Fit the regime HMM before running a regime-switching simulation")
    hmm = joblib.load(HMM_PATH)
    return hmm.simulation_parameters(len(req.assets))


def _run(req, simulation_id):
    start = time.perf_counter()
    common = dict(
        s0=req.initial_prices,
        mu=req.drift,
        sigma=req.volatility,
        corr=req.correlation,
        n_paths=req.paths,
        horizon=req.horizon_days,
        seed=req.seed,
    )
    if req.model == "gbm":
        result = streaming_gbm(**common)
    elif req.model == "merton":
        result = streaming_merton(**common, lam=req.jump_intensity, mu_j=req.jump_mean, sigma_j=req.jump_volatility)
    elif req.model == "bootstrap":
        if req.historical_returns is None:
            raise ValueError("historical_returns is required for stationary bootstrap")
        result = streaming_bootstrap(
            req.historical_returns,
            req.initial_prices,
            req.paths,
            req.horizon_days,
            seed=req.seed,
            mean_block_length=req.mean_block_length,
        )
    elif req.model == "student_t":
        result = streaming_student_t(**common, df=req.student_t_df)
    elif req.model == "regime_gbm":
        regime = _resolve_regime_parameters(req)
        result = streaming_regime_switching(
            req.initial_prices,
            regime["regime_state_drifts"],
            regime["regime_state_covariances"],
            regime["regime_transition_matrix"],
            regime["regime_initial_probabilities"],
            req.paths,
            req.horizon_days,
            seed=req.seed,
        )
    else:
        raise ValueError("Unsupported simulation model")
    terminal_mean = np.asarray(result["mean_terminal"])
    sample = np.asarray(result["sample_paths"])
    output = {
        "paths": req.paths,
        "horizon_days": req.horizon_days,
        "model": req.model,
        "seed": req.seed,
        "assets": req.assets,
        "mean_terminal": terminal_mean.tolist(),
        "median_terminal": np.asarray(result["quantiles_terminal"]["p50"]).tolist(),
        "terminal_quantiles": {k: np.asarray(v).tolist() for k, v in result["quantiles_terminal"].items()},
        "terminal_quantile_99": np.asarray(result["quantiles_terminal"]["p99"]).tolist(),
        "mcse_terminal": np.asarray(result["mcse"]).tolist(),
        "execution_seconds": time.perf_counter() - start,
        "paths_per_second": req.paths / max(time.perf_counter() - start, 1e-12),
        "asset_steps_per_second": req.paths
        * req.horizon_days
        * len(req.assets)
        / max(time.perf_counter() - start, 1e-12),
        "sample_paths": sample.tolist(),
        "maximum_drawdown_mean": result["max_drawdown_mean"],
        "maximum_drawdown_quantiles": result["max_drawdown_quantiles"],
        "streaming": True,
        "chunk_size": result["chunk_size"],
        "memory_note": result["memory_note"],
    }
    if "regime_occupancy" in result:
        output["regime_occupancy"] = result["regime_occupancy"]
    artifact_dir = settings.artifact_dir / "simulations"
    artifact_dir.mkdir(parents=True, exist_ok=True)
    (artifact_dir / f"{simulation_id}.json").write_text(
        json.dumps(output, indent=2, default=lambda x: x.tolist() if hasattr(x, "tolist") else str(x))
    )
    return output


@router.post("/run")
def run(req: SimulationRequest):
    if not (
        len(req.assets) == len(req.initial_prices) == len(req.drift) == len(req.volatility) == len(req.correlation)
    ) or any(len(row) != len(req.assets) for row in req.correlation):
        raise HTTPException(422, "Asset dimensions do not match")
    if req.model == "regime_gbm" and req.regime_state_drifts is not None:
        states = len(req.regime_state_drifts)
        m = len(req.assets)
        if (
            any(len(row) != m for row in req.regime_state_drifts)
            or req.regime_state_covariances is None
            or len(req.regime_state_covariances) != states
            or req.regime_transition_matrix is None
            or len(req.regime_transition_matrix) != states
            or req.regime_initial_probabilities is None
            or len(req.regime_initial_probabilities) != states
        ):
            raise HTTPException(422, "Regime model dimensions do not match the selected assets")
    job_id = str(uuid4())
    future = executor.submit(_run, req, job_id)
    JOBS[job_id] = {"future": future, "created_at": time.time()}
    return {"simulation_id": job_id, "status": "running"}


@router.get("/{simulation_id}")
def get_simulation(simulation_id: str):
    job = JOBS.get(simulation_id)
    if not job:
        artifact = settings.artifact_dir / "simulations" / f"{simulation_id}.json"
        if artifact.exists():
            return {"simulation_id": simulation_id, "status": "completed", "result": json.loads(artifact.read_text())}
        raise HTTPException(404, "Simulation not found")
    f = job["future"]
    if not f.done():
        return {"simulation_id": simulation_id, "status": "running"}
    try:
        return {"simulation_id": simulation_id, "status": "completed", "result": f.result()}
    except Exception as e:
        raise HTTPException(500, str(e))
