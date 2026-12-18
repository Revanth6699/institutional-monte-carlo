import time
from typing import Any

import numpy as np
import pandas as pd
from scipy.stats import qmc

LGBMRegressor: Any = None

try:
    from lightgbm import LGBMRegressor as _LGBMRegressor

    LGBMRegressor = _LGBMRegressor
except Exception:
    pass


class Surrogate:
    def __init__(self, seed=42):
        self.seed = seed
        self.models = {}
        self.feature_count = 0
        self.bounds = None

    def train(self, lower, upper, targets_fn, n_samples=25000, test_size=0.2, target_names=None):
        if LGBMRegressor is None:
            raise RuntimeError("lightgbm is required")
        lower = np.asarray(lower, float)
        upper = np.asarray(upper, float)
        if (
            lower.ndim != 1
            or upper.shape != lower.shape
            or not np.isfinite(lower).all()
            or not np.isfinite(upper).all()
            or np.any(upper <= lower)
        ):
            raise ValueError("Each feature must have finite, strictly ordered lower and upper bounds")
        if not isinstance(n_samples, int) or n_samples < 2:
            raise ValueError("n_samples must be an integer of at least two")
        if not 0 < test_size < 1:
            raise ValueError("test_size must be between zero and one")
        sampler = qmc.LatinHypercube(d=len(lower), seed=self.seed)
        x = qmc.scale(sampler.random(n_samples), lower, upper)
        y = np.asarray(targets_fn(x), float)
        if y.ndim == 1:
            y = y[:, None]
        if y.shape[0] != n_samples or not np.isfinite(y).all():
            raise ValueError("Target function must return finite values for every LHS sample")
        split = int(n_samples * (1 - test_size))
        names = target_names or (
            ["portfolio_cvar_99", "exotic_delta", "exotic_gamma"]
            if y.shape[1] == 3
            else [f"target_{i}" for i in range(y.shape[1])]
        )
        if len(names) != y.shape[1]:
            raise ValueError("target_names must match the target column count")
        columns = [f"feature_{i}" for i in range(x.shape[1])]
        frame = pd.DataFrame(x, columns=columns)
        self.models = {}
        metrics = {}
        for j, name in enumerate(names):
            model = LGBMRegressor(
                n_estimators=350, learning_rate=0.04, max_depth=-1, num_leaves=31, verbosity=-1, random_state=self.seed
            )
            model.fit(frame.iloc[:split], y[:split, j])
            pred = model.predict(frame.iloc[split:])
            self.models[name] = model
            metrics[name] = {
                "mae": float(np.mean(abs(pred - y[split:, j]))),
                "rmse": float(np.sqrt(np.mean((pred - y[split:, j]) ** 2))),
            }
        self.feature_count = len(lower)
        self.bounds = (lower.copy(), upper.copy())
        return {
            "samples": n_samples,
            "training_samples": split,
            "validation_samples": n_samples - split,
            "metrics": metrics,
            "target_names": names,
        }

    def predict(self, x):
        if not self.models:
            raise RuntimeError("Surrogate has not been trained")
        values = np.asarray(x, float).reshape(1, -1)
        if not np.isfinite(values).all():
            raise ValueError("Prediction features must be finite")
        if values.shape[1] != self.feature_count:
            raise ValueError("Feature count does not match the trained surrogate")
        frame = pd.DataFrame(values, columns=[f"feature_{i}" for i in range(self.feature_count)])
        return {name: float(model.predict(frame)[0]) for name, model in self.models.items()}

    def predict_with_latency(self, x):
        start = time.perf_counter()
        prediction = self.predict(x)
        elapsed_ms = (time.perf_counter() - start) * 1000
        out_of_distribution = False
        if self.bounds is not None:
            values = np.asarray(x, float)
            lower, upper = self.bounds
            out_of_distribution = bool(np.any((values < lower) | (values > upper)))
        return {
            "predictions": prediction,
            "inference_latency_ms": elapsed_ms,
            "out_of_distribution": out_of_distribution,
        }


def financial_target_matrix(features, option_type="call", confidence_level=0.99):
    """
    Generate the three financial targets used by the LHS training job.

    Feature order: spot, strike, option volatility, risk-free rate,
    maturity in years, portfolio drift, portfolio volatility, capital.
    The first target is Gaussian parametric portfolio CVaR; Delta and Gamma
    are Black-Scholes-Merton reference sensitivities.
    """
    from scipy.stats import norm

    x = np.asarray(features, dtype=float)
    if x.ndim != 2 or x.shape[1] != 8 or not np.isfinite(x).all():
        raise ValueError("Features must be a finite matrix with eight columns")
    if option_type not in {"call", "put"}:
        raise ValueError("option_type must be call or put")
    spot, strike, volatility, rate, maturity, drift, portfolio_vol, capital = x.T
    if (
        np.any(spot <= 0)
        or np.any(strike <= 0)
        or np.any(volatility <= 0)
        or np.any(maturity <= 0)
        or np.any(portfolio_vol < 0)
        or np.any(capital <= 0)
        or not 0 < confidence_level < 1
    ):
        raise ValueError("Financial feature values are outside their mathematical domains")

    root_t = np.sqrt(maturity)
    sigma_root_t = volatility * root_t
    d1 = (np.log(spot / strike) + (rate + 0.5 * volatility**2) * maturity) / sigma_root_t
    delta = norm.cdf(d1) if option_type == "call" else norm.cdf(d1) - 1.0
    gamma = norm.pdf(d1) / (spot * sigma_root_t)

    z = norm.ppf(confidence_level)
    tail_mean = norm.pdf(z) / (1.0 - confidence_level)
    cvar = capital * (-drift * maturity + portfolio_vol * root_t * tail_mean)
    return np.column_stack([cvar, delta, gamma])
