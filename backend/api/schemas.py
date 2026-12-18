from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class SimulationRequest(StrictModel):
    assets: list[str] = Field(min_length=1)
    initial_prices: list[float] = Field(min_length=1)
    drift: list[float]
    volatility: list[float]
    correlation: list[list[float]]
    paths: int = Field(default=10000, ge=100, le=500000)
    horizon_days: int = Field(default=252, ge=1, le=2520)
    model: Literal["gbm", "merton", "bootstrap", "regime_gbm", "student_t"] = "gbm"
    seed: int = 42
    jump_intensity: float = Field(default=0.2, ge=0)
    jump_mean: float = -0.08
    jump_volatility: float = Field(default=0.15, gt=0)
    historical_returns: list[list[float]] | None = None
    mean_block_length: float = Field(default=10, gt=0)
    regime_state_drifts: list[list[float]] | None = None
    regime_state_covariances: list[list[list[float]]] | None = None
    regime_transition_matrix: list[list[float]] | None = None
    regime_initial_probabilities: list[float] | None = None
    student_t_df: float = Field(default=6, gt=2)


class EuropeanRequest(StrictModel):
    spot: float = Field(gt=0)
    strike: float = Field(gt=0)
    maturity: float = Field(gt=0)
    rate: float
    volatility: float = Field(gt=0)
    option_type: Literal["call", "put"] = "call"
    dividend: float = 0.0
    paths: int = Field(default=100000, ge=100, le=1000000)
    seed: int = 42


class AsianRequest(EuropeanRequest):
    steps: int = Field(default=52, ge=2, le=1000)


class BarrierRequest(EuropeanRequest):
    barrier: float = Field(gt=0)
    barrier_type: Literal["up_and_out", "up_and_in", "down_and_out", "down_and_in"]
    steps: int = Field(default=252, ge=2, le=2000)
    continuous: bool = False


class RiskRequest(StrictModel):
    returns: list[list[float]]
    weights: list[float]
    capital: float = Field(default=1000000, gt=0)


class StressRequest(StrictModel):
    prices: list[float]
    weights: list[float]
    shocks: list[float]
    capital: float = Field(default=1000000, gt=0)


class IngestRequest(StrictModel):
    asset_id: str
    local_csv: str | None = None


class HMMRequest(StrictModel):
    returns: list[list[float]]


class CopulaRequest(StrictModel):
    returns: list[list[float]]
    kind: Literal["gaussian", "student_t"] = "gaussian"
    degrees_of_freedom: float = Field(default=6, gt=2)


class RegimeInferenceRequest(StrictModel):
    returns: list[list[float]]


class GARCHRequest(StrictModel):
    returns: list[float]
    distribution: Literal["normal", "t", "skewt"] = "t"


class HistoricalReplayRequest(StrictModel):
    returns: list[list[float]] = Field(min_length=2)
    weights: list[float] = Field(min_length=1)
    capital: float = Field(default=1_000_000, gt=0)
    horizon_days: int = Field(default=1, ge=1, le=2520)
    dates: list[str] | None = None


class MarketHistoricalReplayRequest(StrictModel):
    assets: list[str] = Field(min_length=1)
    weights: list[float] = Field(min_length=1)
    currency: Literal["native", "INR"] = "native"
    capital: float = Field(default=1_000_000, gt=0)
    horizon_days: int = Field(default=1, ge=1, le=2520)


class SurrogateTrainingRequest(StrictModel):
    lower_bounds: list[float] = Field(min_length=8, max_length=8)
    upper_bounds: list[float] = Field(min_length=8, max_length=8)
    n_samples: int = Field(default=25_000, ge=500, le=25_000)
    test_size: float = Field(default=0.2, gt=0, lt=0.5)
    seed: int = 42
    option_type: Literal["call", "put"] = "call"
    confidence_level: float = Field(default=0.99, gt=0.5, lt=1)


class ResearchReportRequest(StrictModel):
    assets: list[str] = Field(min_length=1)
    weights: list[float] = Field(min_length=1)
    currency: Literal["native", "INR"] = "native"
    capital: float = Field(default=1_000_000, gt=0)
    horizon_days: int = Field(default=1, ge=1, le=2520)
    simulation_id: str | None = None
    format: Literal["pdf", "csv", "json"] = "pdf"


class FactorStressRequest(StrictModel):
    returns: list[list[float]] = Field(min_length=2)
    weights: list[float] = Field(min_length=1)
    rate_durations: list[float] = Field(min_length=1)
    fx_betas: list[float] = Field(min_length=1)
    liquidity_haircuts: list[float] = Field(min_length=1)
    rate_shock_bps: float
    fx_shock_decimal: float
    volatility_multiplier: float = Field(default=1.0, gt=0)
    correlation_multiplier: float = Field(default=1.0, gt=0)
    capital: float = Field(default=1_000_000, gt=0)
    confidence_level: float = Field(default=0.99, gt=0.5, lt=1)
