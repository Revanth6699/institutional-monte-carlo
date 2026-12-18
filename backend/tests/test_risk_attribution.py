import numpy as np
from backend.risk.risk_attribution import full_risk_attribution


def test_tail_attribution_aggregates():
    rng = np.random.default_rng(2)
    r = rng.normal(0, 0.01, (1000, 2))
    x = full_risk_attribution(r, [0.6, 0.4])
    assert np.isclose(sum(x["component_var"]), x["component_var_sum"])
    assert x["expected_shortfall_tail_count"] > 0
