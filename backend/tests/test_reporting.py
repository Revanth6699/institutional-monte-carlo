import json

from backend.telemetry.reporting import build_report


def test_report_exports():
    payload = {"price": 12.3, "paths": 1000}
    body, mime = build_report(payload, "json")
    assert mime == "application/json" and json.loads(body)["price"] == 12.3
    body, mime = build_report(payload, "pdf")
    assert mime == "application/pdf" and body.startswith(b"%PDF")


def test_nested_research_report_exports_all_sections():
    payload = {
        "report_type": "research",
        "calibration": {"observations": 250, "volatility": {"NIFTY50": 0.18}},
        "historical_stress_replay": {"worst_pnl": -12500.0},
    }
    csv_body, csv_mime = build_report(payload, "csv")
    assert csv_mime == "text/csv"
    assert b"calibration.volatility.NIFTY50" in csv_body
    assert b"historical_stress_replay.worst_pnl" in csv_body

    pdf_body, pdf_mime = build_report(payload, "pdf")
    assert pdf_mime == "application/pdf" and pdf_body.startswith(b"%PDF")
