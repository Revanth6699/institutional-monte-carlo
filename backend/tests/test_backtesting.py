import numpy as np
from backend.risk.backtesting import christoffersen_test, kupiec_test, rolling_historical_var_backtest


def test_backtest_statistics():
    x = [False] * 95 + [True] * 5
    assert kupiec_test(x, 0.05)["observations"] == 100
    assert "p_value" in christoffersen_test(x)


def test_rolling_var_backtest_is_chronological():
    rng = np.random.default_rng(4)
    x = rng.normal(0, 0.01, (400, 2))
    result = rolling_historical_var_backtest(x, [0.5, 0.5], 0.99, 100)
    assert result["forecasts"] == 300 and len(result["realized_losses"]) == 300
