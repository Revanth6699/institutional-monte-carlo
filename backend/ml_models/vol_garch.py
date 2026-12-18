from typing import Any

import numpy as np

arch_model: Any = None

try:
    from arch import arch_model as _arch_model

    arch_model = _arch_model
except Exception:
    pass


def fit_garch(returns, distribution="t"):
    if arch_model is None:
        raise RuntimeError("arch is required; install backend requirements")
    x = np.asarray(returns, float)
    x = x[np.isfinite(x)] * 100
    if len(x) < 100:
        raise ValueError("At least 100 observations required")
    fit = arch_model(x, mean="Constant", vol="GARCH", p=1, q=1, dist=distribution, rescale=False).fit(disp="off")
    forecast = fit.forecast(horizon=1, reindex=False)
    from statsmodels.stats.diagnostic import acorr_ljungbox, het_arch

    residuals = np.asarray(fit.std_resid).astype(float)
    lb = acorr_ljungbox(residuals, lags=[10], return_df=True)
    arch_lm = het_arch(residuals, nlags=10)
    return {
        "parameters": {k: float(v) for k, v in fit.params.items()},
        "conditional_volatility": (fit.conditional_volatility / 100).tolist(),
        "next_variance": float(forecast.variance.iloc[-1, 0] / 10000),
        "converged": fit.convergence_flag == 0,
        "log_likelihood": float(fit.loglikelihood),
        "aic": float(fit.aic),
        "diagnostics": {
            "convergence_flag": int(fit.convergence_flag),
            "distribution": distribution,
            "ljung_box_statistic_lag10": float(lb["lb_stat"].iloc[0]),
            "ljung_box_pvalue_lag10": float(lb["lb_pvalue"].iloc[0]),
            "arch_lm_statistic": float(arch_lm[0]),
            "arch_lm_pvalue": float(arch_lm[1]),
            "standardized_residual_count": int(len(residuals)),
        },
    }
