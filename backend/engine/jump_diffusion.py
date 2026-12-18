import numpy as np
from scipy.optimize import minimize


def simulate_merton(
    s0, mu, sigma, corr, horizon_days=252, n_paths=10000, seed=42, lam=0.2, mu_j=-0.08, sigma_j=0.15, dt=1 / 252
):
    s0 = np.asarray(s0, float)
    mu = np.asarray(mu, float)
    sigma = np.asarray(sigma, float)
    m = len(s0)
    rng = np.random.default_rng(seed)
    L = np.linalg.cholesky(corr)
    steps = horizon_days
    z = rng.standard_normal((n_paths, steps, m)) @ L.T
    counts = rng.poisson(lam * dt, (n_paths, steps, m))
    jumps = rng.normal(mu_j, sigma_j, (n_paths, steps, m)) * counts
    kappa = np.exp(mu_j + 0.5 * sigma_j**2) - 1
    inc = (mu - lam * kappa - 0.5 * sigma**2) * dt + sigma * np.sqrt(dt) * z + jumps
    return s0[None, None, :] * np.exp(np.concatenate([np.zeros((n_paths, 1, m)), np.cumsum(inc, axis=1)], axis=1))


def calibrate_jump_mle(returns, dt=1 / 252):
    x = np.asarray(returns, float)
    x = x[np.isfinite(x)]
    if len(x) < 100:
        raise ValueError("At least 100 returns are required for jump calibration")
    scale = max(np.std(x), 1e-5)

    def objective(p):
        lam, mj, sj = p
        sj = max(sj, 1e-6)
        k = max(1, int(np.ceil(lam * dt * 5)))
        from scipy.stats import norm, poisson

        density = np.zeros_like(x)
        for n in range(k + 1):
            density += poisson.pmf(n, lam * dt) * norm.pdf(x, loc=mj * n, scale=np.sqrt(scale**2 * dt + sj**2 * n))
        return -np.sum(np.log(np.maximum(density, 1e-300)))

    res = minimize(objective, [0.2, -0.05, 0.1], bounds=[(1e-5, 20), (-1, 1), (1e-5, 2)], method="L-BFGS-B")
    return {
        "intensity": float(res.x[0]),
        "jump_mean": float(res.x[1]),
        "jump_volatility": float(res.x[2]),
        "success": bool(res.success),
        "objective": float(res.fun),
        "message": str(res.message),
        "identification_note": "Diffusion and jump components may be weakly identified at daily frequency.",
    }
