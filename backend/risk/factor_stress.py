import numpy as np
from scipy.stats import norm

from backend.engine.covariance import nearest_correlation


def factor_stress(
    returns,
    weights,
    rate_durations,
    fx_betas,
    liquidity_haircuts,
    rate_shock_bps,
    fx_shock_decimal,
    volatility_multiplier,
    correlation_multiplier,
    capital=1_000_000,
    confidence_level=0.99,
):
    """
    Apply explicit rate, FX and liquidity shocks and revalue tail risk under
    stressed volatility and correlation assumptions.

    Duration, FX beta and liquidity haircut are per-asset portfolio sensitivities.
    Rate shock is in basis points; FX shock is a decimal return.
    """
    x = np.asarray(returns, dtype=float)
    w = np.asarray(weights, dtype=float)
    duration = np.asarray(rate_durations, dtype=float)
    fx_beta = np.asarray(fx_betas, dtype=float)
    liquidity = np.asarray(liquidity_haircuts, dtype=float)
    n_assets = w.size

    if x.ndim != 2 or x.shape[0] < 2 or x.shape[1] != n_assets:
        raise ValueError("Returns must be a 2D matrix with one column per portfolio asset")
    if any(vector.shape != (n_assets,) for vector in (duration, fx_beta, liquidity)):
        raise ValueError("Weights and all per-asset factor exposure vectors must have matching dimensions")
    if not all(np.isfinite(value).all() for value in (x, w, duration, fx_beta, liquidity)):
        raise ValueError("Returns, weights and factor exposures must be finite")
    if np.any(x <= -1):
        raise ValueError("Simple returns must be greater than -100 percent")
    if np.any(liquidity < 0) or np.any(liquidity > 1):
        raise ValueError("Liquidity haircuts must be between zero and one")
    if not np.isfinite(capital) or capital <= 0:
        raise ValueError("Capital must be positive and finite")
    if not np.isfinite(rate_shock_bps) or not np.isfinite(fx_shock_decimal):
        raise ValueError("Rate and FX shocks must be finite")
    if not np.isfinite(volatility_multiplier) or volatility_multiplier <= 0:
        raise ValueError("Volatility multiplier must be positive and finite")
    if not np.isfinite(correlation_multiplier) or correlation_multiplier <= 0:
        raise ValueError("Correlation multiplier must be positive and finite")
    if not 0.5 < confidence_level < 1:
        raise ValueError("Confidence level must be between 0.5 and 1")

    rate_shock = rate_shock_bps / 10_000.0
    rate_pnl = -capital * float(np.sum(w * duration) * rate_shock)
    fx_pnl = capital * float(np.sum(w * fx_beta) * fx_shock_decimal)
    liquidity_pnl = -capital * float(np.dot(w, liquidity))
    factor_pnl = rate_pnl + fx_pnl + liquidity_pnl

    covariance = np.atleast_2d(np.cov(x, rowvar=False, ddof=1))
    volatility = np.sqrt(np.maximum(np.diag(covariance), 0.0))
    denominator = np.outer(volatility, volatility)
    correlation = np.divide(
        covariance,
        denominator,
        out=np.zeros_like(covariance),
        where=denominator > 0,
    )
    np.fill_diagonal(correlation, 1.0)
    stressed_correlation = correlation.copy()
    off_diagonal = ~np.eye(n_assets, dtype=bool)
    stressed_correlation[off_diagonal] *= correlation_multiplier
    repaired = nearest_correlation(stressed_correlation)
    stressed_volatility = volatility * volatility_multiplier
    stressed_covariance = np.outer(stressed_volatility, stressed_volatility) * repaired["matrix"]

    portfolio_mean = float(np.mean(x, axis=0) @ w)
    portfolio_volatility = float(np.sqrt(max(w @ stressed_covariance @ w, 0.0)))
    z = float(norm.ppf(confidence_level))
    tail_mean = float(norm.pdf(z) / (1.0 - confidence_level))
    stressed_cvar = capital * (-portfolio_mean + portfolio_volatility * tail_mean)

    return {
        "scenario_type": "multi_factor_market_stress",
        "confidence_level": confidence_level,
        "capital": float(capital),
        "rate_shock_bps": float(rate_shock_bps),
        "rate_pnl": rate_pnl,
        "fx_shock_decimal": float(fx_shock_decimal),
        "fx_pnl": fx_pnl,
        "liquidity_pnl": liquidity_pnl,
        "total_deterministic_factor_pnl": factor_pnl,
        "nav_after_factor_shocks": float(capital + factor_pnl),
        "volatility_multiplier": float(volatility_multiplier),
        "correlation_multiplier": float(correlation_multiplier),
        "historical_volatility": volatility.tolist(),
        "stressed_volatility": stressed_volatility.tolist(),
        "historical_correlation": correlation.tolist(),
        "stressed_correlation": repaired["matrix"].tolist(),
        "stressed_correlation_eigenvalues": repaired["eigenvalues"].tolist(),
        "correlation_projection_distance": repaired["frobenius_distance"],
        "stressed_covariance": stressed_covariance.tolist(),
        "stressed_portfolio_volatility": portfolio_volatility,
        "stressed_parametric_cvar": float(stressed_cvar),
        "stressed_parametric_cvar_after_deterministic_factors": float(stressed_cvar - factor_pnl),
        "exposure_conventions": {
            "rate_duration": "positive modified-duration sensitivity; yield rise reduces asset value",
            "fx_beta": "asset return sensitivity to a positive FX decimal return",
            "liquidity_haircut": "direct proportional reduction in asset value",
            "correlation": "off-diagonal historical correlations multiplied then projected to a valid correlation matrix",
        },
    }
