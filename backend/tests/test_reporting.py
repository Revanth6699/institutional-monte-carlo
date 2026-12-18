import json

from backend.telemetry.reporting import build_report


def test_report_exports():
    payload = {"price": 12.3, "paths": 1000}
    body, mime = build_report(payload, "json")
    assert mime == "application/json" and json.loads(body)["price"] == 12.3
    body, mime = build_report(payload, "pdf")
    assert mime == "application/pdf" and body.startswith(b"%PDF")
