import numpy as np


def drawdown_statistics(values):
    x = np.asarray(values, float)
    if x.ndim != 1 or len(x) < 2 or np.any(x <= 0):
        raise ValueError("Positive one-dimensional equity series required")
    peak = np.maximum.accumulate(x)
    dd = x / peak - 1
    maxdd = float(dd.min())
    underwater = dd < 0
    durations = []
    run = 0
    for flag in underwater:
        if flag:
            run += 1
        elif run:
            durations.append(run)
            run = 0
    if run:
        durations.append(run)
    return {
        "maximum_drawdown": maxdd,
        "average_drawdown": float(dd[underwater].mean()) if underwater.any() else 0.0,
        "drawdown_duration_max": max(durations, default=0),
        "drawdown_series": dd.tolist(),
    }
