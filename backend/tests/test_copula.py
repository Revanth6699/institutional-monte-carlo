import numpy as np
from backend.ml_models.copula import fit_copula


def test_gaussian_and_student_copula_fit():
    x = np.random.default_rng(7).standard_t(6, (500, 3))
    g = fit_copula(x, "gaussian")
    t = fit_copula(x, "student_t", 6)
    assert np.asarray(g["correlation"]).shape == (3, 3) and np.isfinite(t["pseudo_log_likelihood"])
