import numpy as np
from backend.risk.drawdown import drawdown_statistics
from backend.risk.expected_shortfall import expected_shortfall


def test_es_and_drawdown():
    x = np.arange(1, 101)
    assert expected_shortfall(x, 0.95)["expected_shortfall"] >= 95
    assert drawdown_statistics([100, 110, 90, 105])["maximum_drawdown"] < 0
