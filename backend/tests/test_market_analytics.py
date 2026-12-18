import numpy as np
import pandas as pd
from backend.api.main import app
from backend.api.routes.data import STATE
from fastapi.testclient import TestClient


def test_native_currency_guard_and_inr_fx_conversion():
    dates = pd.bdate_range("2022-01-03", periods=80, tz="UTC")
    STATE["NIFTY50"] = pd.DataFrame({"Close": np.linspace(15000, 16000, len(dates))}, index=dates)
    STATE["SP500"] = pd.DataFrame({"Close": np.linspace(4000, 4200, len(dates))}, index=dates)
    STATE["USDINR"] = pd.DataFrame({"Close": np.linspace(80, 82, len(dates))}, index=dates)
    for key in ("NIFTY50", "SP500", "USDINR"):
        STATE[key].attrs["dataset_type"] = "historical"
    client = TestClient(app)
    native = client.get("/api/v1/data/analytics", params=[("assets", "NIFTY50"), ("assets", "SP500")])
    assert native.status_code == 422
    inr = client.get("/api/v1/data/analytics", params=[("assets", "NIFTY50"), ("assets", "SP500"), ("currency", "INR")])
    assert inr.status_code == 200 and inr.json()["currency"] == "INR"
    payload = inr.json()
    assert np.allclose(
        np.expm1(np.asarray(payload["historical_returns"])),
        np.asarray(payload["historical_simple_returns"]),
    )


def test_historical_stress_replay_uses_ingested_market_data():
    dates = pd.bdate_range("2023-01-02", periods=90, tz="UTC")
    STATE["NIFTY50"] = pd.DataFrame({"Close": np.linspace(15000, 16500, len(dates))}, index=dates)
    STATE["SP500"] = pd.DataFrame({"Close": np.linspace(4000, 4400, len(dates))}, index=dates)
    STATE["USDINR"] = pd.DataFrame({"Close": np.linspace(80, 83, len(dates))}, index=dates)
    for key in ("NIFTY50", "SP500", "USDINR"):
        STATE[key].attrs["dataset_type"] = "historical"

    client = TestClient(app)
    response = client.post(
        "/api/v1/risk/stress/historical/from-market",
        json={
            "assets": ["NIFTY50", "SP500"],
            "weights": [0.5, 0.5],
            "currency": "INR",
            "capital": 1_000_000,
            "horizon_days": 5,
        },
    )

    assert response.status_code == 200
    result = response.json()
    assert result["scenario_type"] == "rolling_historical_market_replay"
    assert result["assets"] == ["NIFTY50", "SP500"]
    assert result["scenarios"] == 85
    assert result["currency"] == "INR"


def test_research_report_is_assembled_from_ingested_market_data():
    dates = pd.bdate_range("2023-01-02", periods=90, tz="UTC")
    STATE["NIFTY50"] = pd.DataFrame({"Close": np.linspace(15000, 16500, len(dates))}, index=dates)
    STATE["SP500"] = pd.DataFrame({"Close": np.linspace(4000, 4400, len(dates))}, index=dates)
    STATE["USDINR"] = pd.DataFrame({"Close": np.linspace(80, 83, len(dates))}, index=dates)
    for key in ("NIFTY50", "SP500", "USDINR"):
        STATE[key].attrs["dataset_type"] = "historical"

    client = TestClient(app)
    response = client.post(
        "/api/v1/reports/research",
        json={
            "assets": ["NIFTY50", "SP500"],
            "weights": [0.5, 0.5],
            "currency": "INR",
            "capital": 1_000_000,
            "horizon_days": 5,
            "format": "json",
        },
    )

    assert response.status_code == 200
    report = response.json()
    assert report["report_type"] == "institutional_monte_carlo_research_report"
    assert "calibration" in report
    assert "portfolio_risk" in report
    assert "historical_stress_replay" in report
