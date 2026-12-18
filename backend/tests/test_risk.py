import numpy as np
from backend.risk.drawdown import drawdown_statistics
from backend.risk.expected_shortfall import expected_shortfall


def test_es_and_drawdown():
    x = np.arange(1, 101)
    assert expected_shortfall(x, 0.95)["expected_shortfall"] >= 95
    assert drawdown_statistics([100, 110, 90, 105])["maximum_drawdown"] < 0


def test_rolling_historical_replay_compounds_asset_returns():
    from backend.risk.stress_testing import historical_replay

    returns = [[0.10, -0.10], [-0.10, 0.10], [0.05, 0.05]]
    result = historical_replay(returns, [0.5, 0.5], capital=1000, horizon_days=2)

    assert result["scenario_type"] == "rolling_historical_market_replay"
    assert result["scenarios"] == 2
    assert result["horizon_days"] == 2
    assert np.isclose(result["worst_pnl"], -10.0)
    assert result["worst_scenarios"][0]["start_date"] == 0


def test_historical_replay_rejects_invalid_dimensions_and_returns():
    from backend.risk.stress_testing import historical_replay

    import pytest

    with pytest.raises(ValueError):
        historical_replay([[0.01, 0.02], [0.03, 0.04]], [1.0])
    with pytest.raises(ValueError):
        historical_replay([[0.01], [-1.0]], [1.0])


def test_multi_factor_stress_applies_rate_fx_liquidity_volatility_and_correlation():
    from backend.risk.factor_stress import factor_stress

    returns = [
        [0.01, -0.005],
        [-0.02, 0.012],
        [0.006, 0.009],
        [-0.004, -0.008],
        [0.012, 0.003],
    ]
    result = factor_stress(
        returns,
        [0.5, 0.5],
        [5.0, 2.0],
        [1.0, 0.0],
        [0.01, 0.02],
        100.0,
        0.02,
        1.5,
        1.25,
        1_000_000,
    )

    assert np.isclose(result["rate_pnl"], -35_000.0)
    assert np.isclose(result["fx_pnl"], 10_000.0)
    assert np.isclose(result["liquidity_pnl"], -15_000.0)
    assert np.isclose(result["total_deterministic_factor_pnl"], -40_000.0)
    assert min(result["stressed_correlation_eigenvalues"]) >= -1e-8
    assert result["stressed_parametric_cvar"] > 0
