from concurrent.futures import ThreadPoolExecutor
from typing import Any

executor = ThreadPoolExecutor(max_workers=4, thread_name_prefix="quant-job")
JOBS: dict[str, dict[str, Any]] = {}
