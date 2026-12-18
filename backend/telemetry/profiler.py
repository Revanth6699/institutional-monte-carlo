import os
import time
import tracemalloc
from contextlib import contextmanager


@contextmanager
def profile_execution():
    tracemalloc.start()
    start = time.perf_counter()
    cpu = time.process_time()
    try:
        yield
    finally:
        elapsed = time.perf_counter() - start
        cpu_elapsed = time.process_time() - cpu
        current, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        setattr(
            profile_execution,
            "last",
            {
                "wall_seconds": elapsed,
                "cpu_seconds": cpu_elapsed,
                "tracemalloc_current_bytes": current,
                "tracemalloc_peak_bytes": peak,
                "pid": os.getpid(),
                "memory_note": "tracemalloc excludes many native NumPy/BLAS allocations.",
            },
        )


def benchmark_simulation_kernels(paths=20000, steps=60, assets=3, seed=42):
    import numpy as np

    from backend.engine.kernels_numba import NUMBA_AVAILABLE, terminal_gbm_kernel

    rng = np.random.default_rng(seed)
    s0 = np.full(assets, 100.0)
    mu = np.full(assets, 0.06)
    sigma = np.full(assets, 0.2)
    corr = np.full((assets, assets), 0.2)
    np.fill_diagonal(corr, 1.0)
    chol = np.linalg.cholesky(corr)
    z = rng.standard_normal((paths, steps, assets))
    dt = 1 / 252
    start = time.perf_counter()
    reference = np.empty((paths, assets))
    for i in range(paths):
        logp = np.zeros(assets)
        for t in range(steps):
            logp += (mu - 0.5 * sigma**2) * dt + sigma * np.sqrt(dt) * (chol @ z[i, t])
        reference[i] = s0 * np.exp(logp)
    python_seconds = time.perf_counter() - start
    start = time.perf_counter()
    vectorized = s0[None, :] * np.exp(np.sum((mu - 0.5 * sigma**2) * dt + sigma * np.sqrt(dt) * (z @ chol.T), axis=1))
    numpy_seconds = time.perf_counter() - start
    numba_seconds = None
    numba_match = None
    if NUMBA_AVAILABLE:
        terminal_gbm_kernel(s0, mu, sigma, chol, z[:1], dt)
        start = time.perf_counter()
        compiled = terminal_gbm_kernel(s0, mu, sigma, chol, z, dt)
        numba_seconds = time.perf_counter() - start
        numba_match = bool(np.allclose(compiled, vectorized, rtol=1e-10, atol=1e-10))
    return {
        "paths": paths,
        "steps": steps,
        "assets": assets,
        "python_reference_seconds": python_seconds,
        "numpy_vectorized_seconds": numpy_seconds,
        "numba_steady_state_seconds": numba_seconds,
        "python_numpy_speedup": python_seconds / numpy_seconds,
        "numpy_numba_speedup": numpy_seconds / numba_seconds if numba_seconds else None,
        "numba_available": NUMBA_AVAILABLE,
        "numerical_agreement": bool(np.allclose(reference, vectorized, rtol=1e-10, atol=1e-10))
        and (numba_match if numba_match is not None else True),
        "numba_compilation_excluded": True,
        "seed": seed,
    }
