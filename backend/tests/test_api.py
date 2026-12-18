import time
from importlib.util import find_spec

import pytest
from backend.api.main import app
from fastapi.testclient import TestClient


def test_health_and_api_routes():
    c = TestClient(app)
    r = c.get("/health")
    assert r.status_code == 200 and r.json()["status"] == "ok"
    assert c.get("/api/v1/data/assets").status_code == 200
    assert c.get("/api/v1/models/regime/status").status_code == 200


def test_pricing_simulation_and_pdf_report():
    c = TestClient(app)
    p = c.post(
        "/api/v1/pricing/european",
        json={"spot": 100, "strike": 100, "maturity": 1, "rate": 0.03, "volatility": 0.2, "paths": 10000},
    )
    assert p.status_code == 200 and p.json()["price"] > 0
    r = c.post(
        "/api/v1/simulations/run",
        json={
            "assets": ["A"],
            "initial_prices": [100],
            "drift": [0.05],
            "volatility": [0.2],
            "correlation": [[1]],
            "paths": 100,
            "horizon_days": 5,
        },
    )
    assert r.status_code == 200
    sid = r.json()["simulation_id"]
    for _ in range(100):
        poll = c.get(f"/api/v1/simulations/{sid}")
        if poll.json()["status"] == "completed":
            break
        time.sleep(0.02)
    assert poll.json()["status"] == "completed" and poll.json()["result"]["streaming"]
    pdf = c.post("/api/v1/reports/generate", json={"payload": {"price": p.json()["price"]}, "format": "pdf"})
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF")


def test_financial_surrogate_training_and_inference_api():
    if find_spec("lightgbm") is None:
        pytest.skip("LightGBM is not installed in the validation environment")
    client = TestClient(app)
    trained = client.post(
        "/api/v1/models/surrogate/train",
        json={
            "lower_bounds": [50.0, 50.0, 0.1, 0.0, 0.1, -0.1, 0.05, 100_000.0],
            "upper_bounds": [150.0, 150.0, 0.6, 0.1, 2.0, 0.2, 0.5, 1_000_000.0],
            "n_samples": 500,
            "test_size": 0.2,
            "seed": 11,
            "option_type": "call",
            "confidence_level": 0.99,
        },
    )
    assert trained.status_code == 200
    assert trained.json()["fitted"] is True
    assert trained.json()["validation_samples"] == 100

    prediction = client.post(
        "/api/v1/models/surrogate/predict",
        json=[100.0, 100.0, 0.2, 0.03, 1.0, 0.05, 0.15, 1_000_000.0],
    )
    assert prediction.status_code == 200
    assert set(prediction.json()["predictions"]) == {
        "portfolio_cvar_99",
        "option_delta",
        "option_gamma",
    }
    assert prediction.json()["inference_latency_ms"] >= 0


def test_multi_factor_stress_api():
    client = TestClient(app)
    response = client.post(
        "/api/v1/risk/stress/factors",
        json={
            "returns": [
                [0.01, -0.005],
                [-0.02, 0.012],
                [0.006, 0.009],
                [-0.004, -0.008],
                [0.012, 0.003],
            ],
            "weights": [0.5, 0.5],
            "rate_durations": [5.0, 2.0],
            "fx_betas": [1.0, 0.0],
            "liquidity_haircuts": [0.01, 0.02],
            "rate_shock_bps": 100.0,
            "fx_shock_decimal": 0.02,
            "volatility_multiplier": 1.5,
            "correlation_multiplier": 1.25,
            "capital": 1_000_000,
            "confidence_level": 0.99,
        },
    )
    assert response.status_code == 200
    assert response.json()["scenario_type"] == "multi_factor_market_stress"
