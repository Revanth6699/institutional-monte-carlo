import numpy as np


def transition_frequency(states, n_states):
    s = np.asarray(states, int)
    counts = np.zeros((n_states, n_states))
    for a, b in zip(s[:-1], s[1:]):
        counts[a, b] += 1
    row = counts.sum(axis=1, keepdims=True)
    return np.divide(counts, row, out=np.zeros_like(counts), where=row > 0)
