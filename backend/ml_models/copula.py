import numpy as np
from scipy.special import gammaln
from scipy.stats import kendalltau, norm, rankdata, t

from backend.engine.correlation import empirical_tail_dependence


def _student_copula_loglik(u, df):
    z = t.ppf(u, df)
    corr = np.atleast_2d(np.corrcoef(z, rowvar=False))
    sign, ld = np.linalg.slogdet(corr)
    if sign <= 0:
        return -np.inf, corr
    inv = np.linalg.pinv(corr)
    n, d = z.shape
    quad = np.sum((z @ inv) * z, axis=1)
    joint_const = gammaln((df + d) / 2) - gammaln(df / 2) - d / 2 * np.log(df * np.pi) - 0.5 * ld
    joint = joint_const - (df + d) / 2 * np.log1p(quad / df)
    marginal_const = gammaln((df + 1) / 2) - gammaln(df / 2) - 0.5 * np.log(df * np.pi)
    marginal = marginal_const - (df + 1) / 2 * np.log1p(z * z / df)
    return float(np.sum(joint) - np.sum(marginal)), corr


def fit_copula(returns, kind="gaussian", df=6):
    x = np.asarray(returns, float)
    x = x[np.isfinite(x).all(axis=1)]
    n, m = x.shape
    if n < 30:
        raise ValueError("At least 30 rows required")
    u = np.column_stack([(rankdata(x[:, j]) - 0.5) / n for j in range(m)])
    if kind == "gaussian":
        z = norm.ppf(u)
        corr = np.atleast_2d(np.corrcoef(z, rowvar=False))
        sign, ld = np.linalg.slogdet(corr)
        inv = np.linalg.pinv(corr)
        ll = float(-0.5 * n * ld - 0.5 * np.sum(z * (z @ inv - z)))
        fitted_df = None
    elif kind == "student_t":
        from scipy.optimize import minimize_scalar

        opt = minimize_scalar(lambda nu: -_student_copula_loglik(u, nu)[0], bounds=(2.05, 100), method="bounded")
        fitted_df = float(opt.x)
        ll, corr = _student_copula_loglik(u, fitted_df)
    else:
        raise ValueError("kind must be gaussian or student_t")
    tau = np.array([[kendalltau(x[:, i], x[:, j]).statistic for j in range(m)] for i in range(m)])
    tail = empirical_tail_dependence(x, 0.95)
    half = n // 2
    corr_first = np.corrcoef(x[:half], rowvar=False)
    corr_second = np.corrcoef(x[half:], rowvar=False)
    stability = float(np.linalg.norm(np.atleast_2d(corr_first) - np.atleast_2d(corr_second), "fro"))
    return {
        "kind": kind,
        "correlation": corr.tolist(),
        "kendall_tau": tau.tolist(),
        "empirical_upper_tail_dependence": tail.tolist(),
        "dependence_stability_frobenius_distance": stability,
        "degrees_of_freedom": fitted_df,
        "pseudo_log_likelihood": float(ll),
        "observations": n,
        "out_of_sample_likelihood": "Not estimated by this in-sample fit; use a chronological holdout for validation.",
    }
