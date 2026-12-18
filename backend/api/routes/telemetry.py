import os
import platform

from fastapi import APIRouter

from backend.engine.kernels_numba import NUMBA_AVAILABLE
from backend.telemetry.metrics import metrics

router = APIRouter(prefix="/telemetry", tags=["telemetry"])


@router.get("")
def telemetry():
    return {
        "metrics": metrics.snapshot(),
        "runtime": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "cpu_count": os.cpu_count(),
            "numba_available": NUMBA_AVAILABLE,
        },
    }


@router.get("/benchmark")
def benchmark():
    from backend.telemetry.profiler import benchmark_simulation_kernels

    return benchmark_simulation_kernels()
