from concurrent.futures import ThreadPoolExecutor

executor=ThreadPoolExecutor(max_workers=4,thread_name_prefix="quant-job")
JOBS={}
