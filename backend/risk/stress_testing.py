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
