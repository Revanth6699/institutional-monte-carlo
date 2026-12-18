import numpy as np


def expected_shortfall(losses, confidence=0.95):
    x = np.asarray(losses, float)
    x = x[np.isfinite(x)]
    threshold = np.quantile(x, confidence)
    tail = x[x >= threshold]
    return {
        "var": float(threshold),
        "expected_shortfall": float(tail.mean()),
        "tail_sample_count": int(len(tail)),
        "confidence": confidence,
    }
