import numpy as np
from scipy.stats import rankdata


def rank_correlation(x):
    return np.atleast_2d(
        np.corrcoef(
            np.column_stack([rankdata(np.asarray(x)[:, i]) for i in range(np.asarray(x).shape[1])]), rowvar=False
        )
    )


def empirical_tail_dependence(x, q=0.95):
    a = np.asarray(x, float)
    m = a.shape[1]
    out = np.eye(m)
    for i in range(m):
        for j in range(i + 1, m):
            ui = np.quantile(a[:, i], q)
            uj = np.quantile(a[:, j], q)
            v = np.mean((a[:, i] > ui) & (a[:, j] > uj)) / (1 - q)
            out[i, j] = out[j, i] = v
    return out
