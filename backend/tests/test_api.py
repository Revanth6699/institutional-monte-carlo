import time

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
