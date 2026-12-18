import numpy as np


def chunk_rng(seed: int, chunk_id: int):
    return np.random.default_rng(np.random.SeedSequence([int(seed), int(chunk_id)]))
