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
