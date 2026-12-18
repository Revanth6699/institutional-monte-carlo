import numpy as np
import pytest
from backend.ml_models.vol_garch import fit_garch


def test_garch_fit_or_explicit_missing_dependency():
 x=np.random.default_rng(8).standard_t(7,800)*.01
 try: import arch
 except ImportError:
  with pytest.raises(RuntimeError): fit_garch(x)
 else:
  result=fit_garch(x); assert result["next_variance"]>0 and "omega" in result["parameters"]
