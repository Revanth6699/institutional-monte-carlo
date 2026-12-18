import numpy as np
from scipy import stats


def _hist(x, bins=20):
    h, e = np.histogram(x, bins=bins, density=False)
    p = h.astype(float) + 1e-8
    return p / p.sum()


def drift_report(baseline, recent, bins=20, bootstrap=200, seed=7):
    a = np.asarray(baseline, float)
    b = np.asarray(recent, float)
    a = a[np.isfinite(a)]
    b = b[np.isfinite(b)]
    if len(a) < 20 or len(b) < 10:
        raise ValueError("Drift analysis requires at least 20 baseline and 10 recent observations")
    ks = stats.ks_2samp(a, b, method="auto")
    lo = min(a.min(), b.min())
    hi = max(a.max(), b.max())
    edges = np.linspace(lo, hi, bins + 1)
    pa, _ = np.histogram(a, edges)
    pb, _ = np.histogram(b, edges)
    pa = (pa + 1e-6) / (pa.sum() + bins * 1e-6)
    pb = (pb + 1e-6) / (pb.sum() + bins * 1e-6)
    kl = float(np.sum(pa * np.log(pa / pb)))
    psi = float(np.sum((pb - pa) * np.log(pb / pa)))
    rng = np.random.default_rng(seed)
    boot: list[float] = []
    ks_null: list[float] = []
    pooled = np.concatenate([a, b])
    block = max(2, int(round(np.sqrt(len(pooled)))))

    def block_sample(source, n):
        out: list[float] = []
        while len(out) < n:
            start = int(rng.integers(len(source)))
            out.extend(source[(start + np.arange(block)) % len(source)].tolist())
        return np.asarray(out[:n])

    for _ in range(bootstrap):
        aa = block_sample(a, len(a))
        bb = block_sample(b, len(b))
        p1, _ = np.histogram(aa, edges)
        p2, _ = np.histogram(bb, edges)
        p1 = (p1 + 1e-6) / (p1.sum() + bins * 1e-6)
        p2 = (p2 + 1e-6) / (p2.sum() + bins * 1e-6)
        boot.append(np.sum((p2 - p1) * np.log(p2 / p1)))
        null_a = block_sample(pooled, len(a))
        null_b = block_sample(pooled, len(b))
        ks_null.append(stats.ks_2samp(null_a, null_b).statistic)
    block_ks_p = (1 + sum(v >= ks.statistic for v in ks_null)) / (bootstrap + 1)
    return {
        "ks_statistic": float(ks.statistic),
        "ks_pvalue_iid": float(ks.pvalue),
        "ks_pvalue_block_bootstrap": float(block_ks_p),
        "baseline_n": len(a),
        "recent_n": len(b),
        "kl_divergence": kl,
        "psi": psi,
        "psi_block_bootstrap_ci": [float(x) for x in np.quantile(boot, [0.025, 0.975])],
        "bootstrap_replicates": bootstrap,
        "block_length": block,
        "assumptions": "KS iid approximation and moving circular block-bootstrap null calibration are both reported; KL/PSI use shared fixed histogram bins and block-resampling uncertainty.",
    }
