from importlib.util import find_spec

import numpy as np
import pytest
from backend.ml_models.vol_garch import fit_garch


def test_garch_fit_or_explicit_missing_dependency():
    x = np.random.default_rng(8).standard_t(7, 800) * 0.01

    if find_spec("arch") is None:
        with pytest.raises(RuntimeError):
            fit_garch(x)
    else:
        result = fit_garch(x)
        assert result["next_variance"] > 0
        assert "omega" in result["parameters"]
