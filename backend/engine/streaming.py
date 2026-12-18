import numpy as np

from .random_streams import chunk_rng


def streaming_gbm(s0, mu, sigma, corr, n_paths=100000, horizon=252, chunk_size=10000, seed=42, quantile=0.99):
    s0 = np.asarray(s0, float)
    mu = np.asarray(mu, float)
    sigma = np.asarray(sigma, float)
    chol = np.linalg.cholesky(corr)
    m = len(s0)
    count = 0
    mean = np.zeros(m)
    m2 = np.zeros(m)
    terminal = []
    path_count = 0
    sample_paths: list[list[list[float]]] = []
    max_drawdowns: list[float] = []
    for chunk_id, start in enumerate(range(0, n_paths, chunk_size)):
        n = min(chunk_size, n_paths - start)
        rng = chunk_rng(seed, chunk_id)
        z = rng.standard_normal((n, horizon, m)) @ chol.T
        logret = (mu - 0.5 * sigma**2) / 252 + sigma / np.sqrt(252) * z
        terminal_chunk = s0[None, :] * np.exp(logret.sum(axis=1))
        terminal.append(terminal_chunk)
        price_paths = s0[None, None, :] * np.exp(
            np.concatenate([np.zeros((n, 1, m)), np.cumsum(logret, axis=1)], axis=1)
        )
        peaks = np.maximum.accumulate(price_paths, axis=1)
        max_drawdowns.extend(np.min(price_paths / peaks - 1, axis=1).min(axis=1).tolist())
        if len(sample_paths) < 100:
            take = min(100 - len(sample_paths), n)
            sample_log = np.concatenate([np.zeros((take, 1, m)), np.cumsum(logret[:take], axis=1)], axis=1)
            sample_paths.extend((s0[None, None, :] * np.exp(sample_log)).tolist())
        for row in terminal_chunk:
            count += 1
            delta = row - mean
            mean += delta / count
            m2 += delta * (row - mean)
        path_count += n
    values = np.concatenate(terminal, axis=0)
    return {
        "mean_terminal": mean,
        "variance_terminal": m2 / (count - 1),
        "mcse": np.sqrt(m2 / (count - 1) / count),
        "quantile_terminal": np.quantile(values, quantile, axis=0),
        "quantiles_terminal": {
            "p05": np.quantile(values, 0.05, axis=0),
            "p50": np.quantile(values, 0.50, axis=0),
            "p95": np.quantile(values, 0.95, axis=0),
            "p99": np.quantile(values, 0.99, axis=0),
        },
        "quantile_level": quantile,
        "paths": path_count,
        "chunk_size": chunk_size,
        "sample_paths": sample_paths,
        "max_drawdown_mean": float(np.mean(max_drawdowns)),
        "max_drawdown_quantiles": {
            "p05": float(np.quantile(max_drawdowns, 0.05)),
            "p50": float(np.quantile(max_drawdowns, 0.5)),
            "p95": float(np.quantile(max_drawdowns, 0.95)),
        },
        "stored_terminal_values_only": True,
        "memory_note": "Full path tensor is not retained; terminal vectors are retained for exact quantiles.",
    }


def streaming_merton(
    s0,
    mu,
    sigma,
    corr,
    n_paths=100000,
    horizon=252,
    chunk_size=10000,
    seed=42,
    lam=0.2,
    mu_j=-0.08,
    sigma_j=0.15,
    quantile=0.99,
):
    from .jump_diffusion import simulate_merton

    s0 = np.asarray(s0, float)
    terminal = []
    sample_paths: list[list[list[float]]] = []
    count = 0
    mean = np.zeros(len(s0))
    m2 = np.zeros(len(s0))
    max_drawdowns: list[float] = []
    for chunk_id, start in enumerate(range(0, n_paths, chunk_size)):
        n = min(chunk_size, n_paths - start)
        paths = simulate_merton(s0, mu, sigma, corr, horizon, n, seed + chunk_id, lam, mu_j, sigma_j)
        end = paths[:, -1, :]
        terminal.append(end)
        max_drawdowns.extend(np.min(paths / np.maximum.accumulate(paths, axis=1) - 1, axis=1).min(axis=1).tolist())
        if len(sample_paths) < 100:
            sample_paths.extend(paths[: min(100 - len(sample_paths), n)].tolist())
        for row in end:
            count += 1
            delta = row - mean
            mean += delta / count
            m2 += delta * (row - mean)
    values = np.concatenate(terminal, axis=0)
    variance = m2 / max(count - 1, 1)
    return {
        "mean_terminal": mean,
        "variance_terminal": variance,
        "mcse": np.sqrt(variance / count),
        "quantile_terminal": np.quantile(values, quantile, axis=0),
        "quantiles_terminal": {
            "p05": np.quantile(values, 0.05, axis=0),
            "p50": np.quantile(values, 0.50, axis=0),
            "p95": np.quantile(values, 0.95, axis=0),
            "p99": np.quantile(values, 0.99, axis=0),
        },
        "quantile_level": quantile,
        "paths": count,
        "chunk_size": chunk_size,
        "sample_paths": sample_paths,
        "max_drawdown_mean": float(np.mean(max_drawdowns)),
        "max_drawdown_quantiles": {
            "p05": float(np.quantile(max_drawdowns, 0.05)),
            "p50": float(np.quantile(max_drawdowns, 0.5)),
            "p95": float(np.quantile(max_drawdowns, 0.95)),
        },
        "stored_terminal_values_only": True,
        "memory_note": "Chunked path generation; only terminal vectors, drawdown summaries and up to 100 sample paths are retained.",
    }


def streaming_bootstrap(
    returns, s0, n_paths=100000, horizon=252, chunk_size=10000, seed=42, mean_block_length=10, quantile=0.99
):
    from .bootstrap import stationary_bootstrap

    x = np.asarray(returns, float)
    s0 = np.asarray(s0, float)
    terminal: list[np.ndarray] = []
    sample_paths: list[list[list[float]]] = []
    count = 0
    mean = np.zeros(len(s0))
    m2 = np.zeros(len(s0))
    max_drawdowns: list[float] = []
    for chunk_id, start in enumerate(range(0, n_paths, chunk_size)):
        n = min(chunk_size, n_paths - start)
        sampled = stationary_bootstrap(x, n, horizon, mean_block_length, seed + chunk_id)
        paths = s0[None, None, :] * np.exp(
            np.concatenate([np.zeros((n, 1, len(s0))), np.cumsum(sampled, axis=1)], axis=1)
        )
        end = paths[:, -1, :]
        terminal.append(end)
        max_drawdowns.extend(np.min(paths / np.maximum.accumulate(paths, axis=1) - 1, axis=1).min(axis=1).tolist())
        if len(sample_paths) < 100:
            sample_paths.extend(paths[: min(100 - len(sample_paths), n)].tolist())
        for row in end:
            count += 1
            delta = row - mean
            mean += delta / count
            m2 += delta * (row - mean)
    values = np.concatenate(terminal, axis=0)
    variance = m2 / max(count - 1, 1)
    return {
        "mean_terminal": mean,
        "variance_terminal": variance,
        "mcse": np.sqrt(variance / count),
        "quantile_terminal": np.quantile(values, quantile, axis=0),
        "quantiles_terminal": {
            "p05": np.quantile(values, 0.05, axis=0),
            "p50": np.quantile(values, 0.50, axis=0),
            "p95": np.quantile(values, 0.95, axis=0),
            "p99": np.quantile(values, 0.99, axis=0),
        },
        "quantile_level": quantile,
        "paths": count,
        "chunk_size": chunk_size,
        "sample_paths": sample_paths,
        "max_drawdown_mean": float(np.mean(max_drawdowns)),
        "max_drawdown_quantiles": {
            "p05": float(np.quantile(max_drawdowns, 0.05)),
            "p50": float(np.quantile(max_drawdowns, 0.5)),
            "p95": float(np.quantile(max_drawdowns, 0.95)),
        },
        "stored_terminal_values_only": True,
        "memory_note": "Chunked stationary bootstrap; only terminal vectors, drawdown summaries and up to 100 sample paths are retained.",
    }


def streaming_regime_switching(
    s0,
    state_drifts,
    state_covariances,
    transition_matrix,
    initial_probabilities,
    n_paths=100000,
    horizon=252,
    chunk_size=10000,
    seed=42,
):
    from .simulator import simulate_regime_switching

    s0 = np.asarray(s0, float)
    terminal: list[np.ndarray] = []
    sample_paths: list[list[list[float]]] = []
    count = 0
    mean = np.zeros(len(s0))
    m2 = np.zeros(len(s0))
    max_drawdowns: list[float] = []
    occupancy: list[np.ndarray] = []
    for chunk_id, start in enumerate(range(0, n_paths, chunk_size)):
        n = min(chunk_size, n_paths - start)
        result = simulate_regime_switching(
            s0, state_drifts, state_covariances, transition_matrix, initial_probabilities, n, horizon, seed + chunk_id
        )
        paths = result["paths"]
        end = paths[:, -1, :]
        terminal.append(end)
        occupancy.append(result["occupancy"])
        max_drawdowns.extend(np.min(paths / np.maximum.accumulate(paths, axis=1) - 1, axis=1).min(axis=1).tolist())
        if len(sample_paths) < 100:
            sample_paths.extend(paths[: min(100 - len(sample_paths), n)].tolist())
        for row in end:
            count += 1
            delta = row - mean
            mean += delta / count
            m2 += delta * (row - mean)
    values = np.concatenate(terminal, axis=0)
    variance = m2 / max(count - 1, 1)
    return {
        "mean_terminal": mean,
        "variance_terminal": variance,
        "mcse": np.sqrt(variance / count),
        "quantile_terminal": np.quantile(values, 0.99, axis=0),
        "quantiles_terminal": {
            "p05": np.quantile(values, 0.05, axis=0),
            "p50": np.quantile(values, 0.50, axis=0),
            "p95": np.quantile(values, 0.95, axis=0),
            "p99": np.quantile(values, 0.99, axis=0),
        },
        "paths": count,
        "chunk_size": chunk_size,
        "sample_paths": sample_paths,
        "max_drawdown_mean": float(np.mean(max_drawdowns)),
        "max_drawdown_quantiles": {
            "p05": float(np.quantile(max_drawdowns, 0.05)),
            "p50": float(np.quantile(max_drawdowns, 0.5)),
            "p95": float(np.quantile(max_drawdowns, 0.95)),
        },
        "regime_occupancy": np.mean(occupancy, axis=0).tolist(),
        "stored_terminal_values_only": True,
        "memory_note": "Chunked regime-switching simulation; only terminal vectors, regime occupancy, drawdown summaries and up to 100 sample paths are retained.",
    }


def streaming_student_t(s0, mu, sigma, corr, n_paths=100000, horizon=252, chunk_size=10000, seed=42, df=6):
    from .simulator import simulate_student_t_gbm

    s0 = np.asarray(s0, float)
    terminal: list[np.ndarray] = []
    sample_paths: list[list[list[float]]] = []
    count = 0
    mean = np.zeros(len(s0))
    m2 = np.zeros(len(s0))
    max_drawdowns: list[float] = []
    for chunk_id, start in enumerate(range(0, n_paths, chunk_size)):
        n = min(chunk_size, n_paths - start)
        paths = simulate_student_t_gbm(s0, mu, sigma, corr, horizon, n, df, seed + chunk_id)
        end = paths[:, -1, :]
        terminal.append(end)
        max_drawdowns.extend(np.min(paths / np.maximum.accumulate(paths, axis=1) - 1, axis=1).min(axis=1).tolist())
        if len(sample_paths) < 100:
            sample_paths.extend(paths[: min(100 - len(sample_paths), n)].tolist())
        for row in end:
            count += 1
            delta = row - mean
            mean += delta / count
            m2 += delta * (row - mean)
    values = np.concatenate(terminal, axis=0)
    variance = m2 / max(count - 1, 1)
    return {
        "mean_terminal": mean,
        "variance_terminal": variance,
        "mcse": np.sqrt(variance / count),
        "quantile_terminal": np.quantile(values, 0.99, axis=0),
        "quantiles_terminal": {
            "p05": np.quantile(values, 0.05, axis=0),
            "p50": np.quantile(values, 0.50, axis=0),
            "p95": np.quantile(values, 0.95, axis=0),
            "p99": np.quantile(values, 0.99, axis=0),
        },
        "paths": count,
        "chunk_size": chunk_size,
        "sample_paths": sample_paths,
        "max_drawdown_mean": float(np.mean(max_drawdowns)),
        "max_drawdown_quantiles": {
            "p05": float(np.quantile(max_drawdowns, 0.05)),
            "p50": float(np.quantile(max_drawdowns, 0.5)),
            "p95": float(np.quantile(max_drawdowns, 0.95)),
        },
        "stored_terminal_values_only": True,
        "memory_note": "Chunked multivariate Student-t innovation simulation; only terminal vectors, drawdown summaries and up to 100 sample paths are retained.",
        "degrees_of_freedom": df,
    }
