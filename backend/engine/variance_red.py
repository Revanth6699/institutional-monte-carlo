import numpy as np


def antithetic_normal(rng, shape):
    n = shape[0]
    half = (n + 1) // 2
    z = rng.standard_normal((half, *shape[1:]))
    return np.concatenate([z, -z], axis=0)[:n]


def control_variate(x, y, expected_y, pilot=None):
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    if x.shape != y.shape or x.ndim != 1:
        raise ValueError("Control and target samples must be equal-length vectors")
    if pilot is not None:
        px, py = map(lambda z: np.asarray(z, float), pilot)
        beta = float(np.cov(px, py, ddof=1)[0, 1] / np.var(py, ddof=1))
    else:
        beta = float(np.cov(x, y, ddof=1)[0, 1] / np.var(y, ddof=1)) if np.var(y, ddof=1) > 0 else 0.0
    adjusted = x - beta * (y - expected_y)
    v0 = float(np.var(x, ddof=1))
    v1 = float(np.var(adjusted, ddof=1))
    return {
        "estimate": float(adjusted.mean()),
        "beta": beta,
        "correlation": float(np.corrcoef(x, y)[0, 1]),
        "plain_variance": v0,
        "adjusted_variance": v1,
        "variance_reduction_ratio": v0 / v1 if v1 > 0 else float("inf"),
        "mcse": float(adjusted.std(ddof=1) / np.sqrt(len(adjusted))),
    }
