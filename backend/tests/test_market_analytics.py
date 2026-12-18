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
