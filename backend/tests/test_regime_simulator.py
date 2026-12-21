import numpy as np

from backend.engine.simulator import simulate_regime_switching


def test_regime_switching_paths_and_occupancy():
    r = simulate_regime_switching(
        [100.0], [[0.05], [0.1]], [[[0.04]], [[0.09]]], [[0.9, 0.1], [0.2, 0.8]], [1.0, 0.0], 100, 20, seed=4
    )
    assert r["paths"].shape == (100, 21, 1)
    assert np.all(r["paths"] > 0)
    assert np.isclose(r["occupancy"].sum(), 1)


def test_hmm_parameters_are_annualized_for_regime_simulation():
    from types import SimpleNamespace
    from backend.ml_models.regime_hmm import RegimeHMM

    hmm = RegimeHMM(n_states=2)
    hmm.order = np.array([0, 1])
    hmm.model = SimpleNamespace(
        means_=np.array([[0.001, 0.02], [-0.002, 0.03]]),
        covars_=np.array([[[0.0004, 0.0], [0.0, 0.0001]], [[0.0009, 0.0], [0.0, 0.0002]]]),
        transmat_=np.array([[0.9, 0.1], [0.2, 0.8]]),
        startprob_=np.array([0.6, 0.4]),
    )

    params = hmm.simulation_parameters(1)

    assert np.allclose(
        params["regime_state_drifts"],
        [[(0.001 + 0.5 * 0.0004) * 252], [(-0.002 + 0.5 * 0.0009) * 252]],
    )
    assert np.allclose(params["regime_state_covariances"], [[[0.0004 * 252]], [[0.0009 * 252]]])
    assert np.allclose(params["regime_transition_matrix"], [[0.9, 0.1], [0.2, 0.8]])
    assert np.allclose(params["regime_initial_probabilities"], [0.6, 0.4])


def test_regime_simulation_uses_saved_hmm_when_parameters_are_omitted(monkeypatch, tmp_path):
    from backend.api.schemas import SimulationRequest
    from backend.api.routes import simulations

    class SavedHMM:
        def simulation_parameters(self, n_assets):
            assert n_assets == 1
            return {
                "regime_state_drifts": [[0.1]],
                "regime_state_covariances": [[[0.04]]],
                "regime_transition_matrix": [[1.0]],
                "regime_initial_probabilities": [1.0],
            }

    artifact = tmp_path / "regime_hmm.joblib"
    artifact.write_bytes(b"saved")
    monkeypatch.setattr(simulations, "HMM_PATH", artifact)
    monkeypatch.setattr(simulations.joblib, "load", lambda path: SavedHMM())

    request = SimulationRequest(
        assets=["NIFTY50"],
        initial_prices=[100.0],
        drift=[0.1],
        volatility=[0.2],
        correlation=[[1.0]],
        model="regime_gbm",
    )

    params = simulations._resolve_regime_parameters(request)
    assert params["regime_state_drifts"] == [[0.1]]
    assert params["regime_transition_matrix"] == [[1.0]]
