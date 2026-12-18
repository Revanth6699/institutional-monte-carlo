import numpy as np
import pandas as pd


def generate_synthetic_market(n=1500, assets=("NIFTY50", "SP500", "GOLD", "USDINR"), seed=2026, df=6):
    if df <= 2:
        raise ValueError("Student-t degrees of freedom must exceed 2")
    rng = np.random.default_rng(seed)
    m = len(assets)
    corr = np.full((m, m), 0.25)
    np.fill_diagonal(corr, 1.0)
    chol = np.linalg.cholesky(corr)
    z = rng.standard_normal((n, m)) @ chol.T
    u = rng.chisquare(df, (n, 1))
    t = z / np.sqrt(u / df) * np.sqrt((df - 2) / df)
    mu = np.array([0.08, 0.07, 0.025, 0.01])[:m]
    vol = np.array([0.18, 0.16, 0.14, 0.05])[:m]
    ret = mu / 252 + vol / np.sqrt(252) * t
    prices = 100 * np.exp(np.cumsum(ret, axis=0))
    idx = pd.bdate_range(end=pd.Timestamp.utcnow().normalize(), periods=n, tz="UTC")
    out = pd.DataFrame(prices, index=idx, columns=assets)
    out.attrs.update(
        {"dataset_type": "synthetic", "seed": seed, "generator": "correlated multivariate Student-t", "df": df}
    )
    return out


def estimate_student_t_df(returns):
    from scipy.optimize import minimize_scalar
    from scipy.stats import t

    x = np.asarray(returns, float)
    x = x[np.isfinite(x)]
    if len(x) < 50:
        raise ValueError("At least 50 observations are required to estimate Student-t degrees of freedom")
    mean = x.mean()
    scale = x.std(ddof=1)
    if scale <= 0:
        raise ValueError("Returns must have positive variance")
    z = (x - mean) / scale
    result = minimize_scalar(
        lambda nu: -float(np.sum(t.logpdf(z, df=nu) - np.log(scale))), bounds=(2.01, 100), method="bounded"
    )
    return {
        "degrees_of_freedom": float(result.x),
        "negative_log_likelihood": float(result.fun),
        "success": bool(result.success),
        "observations": len(x),
        "finite_variance_constraint": "> 2",
    }
