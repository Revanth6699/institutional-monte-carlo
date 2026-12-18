import numpy as np


def apply_shocks(prices, weights, shocks, capital=1_000_000):
    p = np.asarray(prices, float)
    w = np.asarray(weights, float)
    s = np.asarray(shocks, float)
    if p.shape != w.shape or p.shape != s.shape:
        raise ValueError("Prices, weights and shocks must have matching dimensions")
    asset_pnl = capital * w * s
    pnl = float(asset_pnl.sum())
    return {
        "portfolio_pnl": pnl,
        "nav_after": float(capital + pnl),
        "nav_change_pct": pnl / capital * 100,
        "asset_contributions": asset_pnl.tolist(),
        "scenario_type": "hypothetical user-defined shock",
    }


def historical_replay(returns, weights, capital=1_000_000, horizon_days=1, dates=None):
    """
    Replay every rolling historical return window against current portfolio capital.

    Asset returns are compounded within each window before applying the
    portfolio's starting weights. Losses are reported as positive VaR/ES values.
    """
    x = np.asarray(returns, dtype=float)
    w = np.asarray(weights, dtype=float)
    if x.ndim != 2 or x.shape[0] < 2 or x.shape[1] != w.size:
        raise ValueError("Returns must be a 2D matrix with one column per portfolio weight")
    if not np.isfinite(x).all() or not np.isfinite(w).all():
        raise ValueError("Returns and weights must contain only finite values")
    if np.any(x <= -1):
        raise ValueError("Simple returns must be greater than -100 percent")
    if not np.isfinite(capital) or capital <= 0:
        raise ValueError("Capital must be positive and finite")
    if not isinstance(horizon_days, int) or horizon_days < 1 or horizon_days > x.shape[0]:
        raise ValueError("horizon_days must be between 1 and the number of observations")
    if dates is not None and len(dates) != len(x):
        raise ValueError("dates must have one entry per return observation")

    windows = np.lib.stride_tricks.sliding_window_view(x, horizon_days, axis=0)
    asset_returns = np.prod(1.0 + windows, axis=-1) - 1.0
    portfolio_returns = asset_returns @ w
    pnl = capital * portfolio_returns
    losses = -pnl
    var_95 = float(np.quantile(losses, 0.95))
    var_99 = float(np.quantile(losses, 0.99))
    tail_95 = losses[losses >= var_95]
    tail_99 = losses[losses >= var_99]
    worst_indices = np.argsort(pnl)[: min(10, len(pnl))]
    start_dates = None
    end_dates = None
    if dates is not None:
        start_dates = [str(dates[int(i)]) for i in worst_indices]
        end_dates = [str(dates[int(i) + horizon_days - 1]) for i in worst_indices]

    return {
        "scenario_type": "rolling_historical_market_replay",
        "observations": int(len(x)),
        "scenarios": int(len(pnl)),
        "horizon_days": horizon_days,
        "capital": float(capital),
        "var_95_loss": var_95,
        "var_99_loss": var_99,
        "expected_shortfall_95_loss": float(tail_95.mean()),
        "expected_shortfall_99_loss": float(tail_99.mean()),
        "worst_pnl": float(pnl.min()),
        "best_pnl": float(pnl.max()),
        "worst_nav_after": float(capital + pnl.min()),
        "worst_scenarios": [
            {
                "start_date": start_dates[j] if start_dates is not None else int(i),
                "end_date": end_dates[j] if end_dates is not None else int(i + horizon_days - 1),
                "portfolio_return": float(portfolio_returns[i]),
                "pnl": float(pnl[i]),
                "nav_after": float(capital + pnl[i]),
                "asset_returns": asset_returns[i].tolist(),
            }
            for j, i in enumerate(worst_indices)
        ],
    }
