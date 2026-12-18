import numpy as np
from sklearn.covariance import LedoitWolf


def covariance_estimates(returns, decay=0.94):
    x = np.asarray(returns, float)
    x = x[np.isfinite(x).all(axis=1)]
    if x.ndim != 2 or len(x) < 2:
        raise ValueError("At least two synchronized return rows are required")
    sample = np.cov(x, rowvar=False, ddof=1)
    corr = np.corrcoef(x, rowvar=False)
    w = np.power(decay, np.arange(len(x) - 1, -1, -1))
    w = w / w.sum()
    mean = np.average(x, axis=0, weights=w)
    centered = x - mean
    ew = (centered * w[:, None]).T @ centered
    lw = LedoitWolf().fit(x).covariance_
    return {
        "sample_covariance": sample,
        "correlation": corr,
        "ewma_covariance": ew,
        "ledoit_wolf_covariance": lw,
        "observations": len(x),
    }


def nearest_correlation(matrix, tol=1e-10, max_iter=1000):
    a = np.asarray(matrix, float)
    a = (a + a.T) / 2
    if a.ndim != 2 or a.shape[0] != a.shape[1]:
        raise ValueError("Correlation matrix must be square")
    y = a.copy()
    delta = np.zeros_like(a)
    converged = False
    for it in range(max_iter):
        r = y - delta
        vals, vecs = np.linalg.eigh((r + r.T) / 2)
        x = (vecs * np.maximum(vals, 0)) @ vecs.T
        delta = x - r
        old = y.copy()
        y = x.copy()
        np.fill_diagonal(y, 1.0)
        y = (y + y.T) / 2
        if np.linalg.norm(y - old, "fro") < tol:
            converged = True
            break
    # Final PSD projection followed by diagonal normalization.
    vals, vecs = np.linalg.eigh(y)
    y = (vecs * np.maximum(vals, 1e-12)) @ vecs.T
    d = np.sqrt(np.diag(y))
    y = y / np.outer(d, d)
    np.fill_diagonal(y, 1.0)
    eig = np.linalg.eigvalsh(y)
    return {
        "matrix": y,
        "eigenvalues": eig,
        "frobenius_distance": float(np.linalg.norm(y - a, "fro")),
        "converged": converged,
        "iterations": it + 1,
        "condition_number": float(np.linalg.cond(y)),
    }


def cholesky_factor(corr, repair=False):
    c = np.asarray(corr, float)
    if repair:
        c = nearest_correlation(c)["matrix"]
    return np.linalg.cholesky(c)
