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


def test_long_series_does_not_break_pdf_and_remains_complete_in_data_exports():
    drawdown_series = [index / 10000 for index in range(4724)]
    payload = {
        "report_type": "research",
        "portfolio_risk": {"maximum_drawdown": {"drawdown_series": drawdown_series}},
    }

    pdf_body, pdf_mime = build_report(payload, "pdf")
    assert pdf_mime == "application/pdf"
    assert pdf_body.startswith(b"%PDF")

    csv_body, csv_mime = build_report(payload, "csv")
    assert csv_mime == "text/csv"
    assert b"portfolio_risk.maximum_drawdown.drawdown_series" in csv_body
    assert str(drawdown_series[-1]).encode() in csv_body

    json_body, json_mime = build_report(payload, "json")
    assert json_mime == "application/json"
    assert json.loads(json_body)["portfolio_risk"]["maximum_drawdown"]["drawdown_series"] == drawdown_series
