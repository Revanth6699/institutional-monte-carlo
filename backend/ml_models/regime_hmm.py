import numpy as np

try:
    from hmmlearn.hmm import GaussianHMM
except Exception:
    GaussianHMM = None


class RegimeHMM:
    def __init__(self, n_states=3, seed=42):
        self.n_states = n_states
        self.seed = seed
        self.model = None
        self.order = None

    @staticmethod
    def _features(x):
        import pandas as pd

        cross_sectional = np.mean(x * x, axis=1)
        rolling_series = pd.Series(cross_sectional).rolling(20, min_periods=5).mean()
        rolling_values = rolling_series.fillna(pd.Series(cross_sectional).expanding().mean()).to_numpy()
        return np.column_stack([x, np.sqrt(np.maximum(rolling_values, 0))])

    def fit(self, returns):
        if GaussianHMM is None:
            raise RuntimeError("hmmlearn is required; install backend requirements")
        x = np.asarray(returns, float)
        x = x[np.isfinite(x).all(axis=1)]
        if len(x) < max(100, self.n_states * 20):
            raise ValueError("Insufficient observations for HMM")
        features = self._features(x)
        self.model = GaussianHMM(
            n_components=self.n_states,
            covariance_type="diag",
            n_iter=300,
            random_state=self.seed,
            min_covar=1e-6,
            tol=1e-4,
        ).fit(features)
        cov = self.model.covars_
        traces = np.trace(cov, axis1=1, axis2=2)
        self.order = np.argsort(traces)
        return self.status()

    def simulation_parameters(self, n_assets):
        """Return annualized regime parameters for the asset-return dimensions."""
        if self.model is None or self.order is None:
            raise RuntimeError("HMM has not been fitted")
        means = np.asarray(self.model.means_, dtype=float)[self.order]
        covariances = np.asarray(self.model.covars_, dtype=float)[self.order]
        if means.shape[1] != n_assets + 1:
            raise ValueError(
                f"Fitted HMM expects {means.shape[1] - 1} assets, but simulation has {n_assets}"
            )

        daily_covariances = covariances[:, :n_assets, :n_assets]
        daily_means = means[:, :n_assets]
        annual_covariances = daily_covariances * 252
        annual_drifts = (
            daily_means + 0.5 * np.diagonal(daily_covariances, axis1=1, axis2=2)
        ) * 252
        return {
            "regime_state_drifts": annual_drifts.tolist(),
            "regime_state_covariances": annual_covariances.tolist(),
            "regime_transition_matrix": self.model.transmat_[np.ix_(self.order, self.order)].tolist(),
            "regime_initial_probabilities": self.model.startprob_[self.order].tolist(),
        }

    def filtered_probabilities(self, returns):
        if self.model is None:
            raise RuntimeError("HMM has not been fitted")
        x = np.asarray(returns, float)
        features = self._features(x)
        logp = self.model._compute_log_likelihood(features)
        trans = np.maximum(self.model.transmat_, 1e-300)
        alpha = np.log(np.maximum(self.model.startprob_, 1e-300)) + logp[0]
        alpha -= np.logaddexp.reduce(alpha)
        rows = [np.exp(alpha)]
        for t in range(1, len(features)):
            alpha = np.logaddexp.reduce(alpha[:, None] + np.log(trans), axis=0) + logp[t]
            alpha -= np.logaddexp.reduce(alpha)
            rows.append(np.exp(alpha))
        p = np.asarray(rows)[:, self.order]
        return p

    def smoothed_probabilities(self, returns):
        if self.model is None:
            raise RuntimeError("HMM has not been fitted")
        x = np.asarray(returns, float)
        features = self._features(x)
        probabilities = self.model.predict_proba(features)
        return probabilities[:, self.order]

    def status(self):
        if self.model is None:
            return {"fitted": False}
        if self.order is None:
            raise RuntimeError("HMM state ordering is unavailable")
        idx = self.order
        covariances = self.model.covars_[idx]
        cholesky = [np.linalg.cholesky(c).tolist() for c in covariances]
        return {
            "fitted": True,
            "states": self.n_states,
            "means": self.model.means_[idx].tolist(),
            "covariances": covariances.tolist(),
            "state_cholesky_factors": cholesky,
            "transition_matrix": self.model.transmat_[np.ix_(idx, idx)].tolist(),
            "initial_probabilities": self.model.startprob_[idx].tolist(),
            "log_likelihood": float(self.model.monitor_.history[-1]),
            "converged": bool(self.model.monitor_.converged),
            "state_order": "ascending covariance trace",
        }
