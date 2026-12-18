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
        if lower.ndim != 1 or upper.shape != lower.shape or np.any(upper <= lower):
            raise ValueError("Each feature must have a finite lower and upper bound")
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
