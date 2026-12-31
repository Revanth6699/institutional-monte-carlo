from __future__ import annotations

import csv
import io
import json
from datetime import datetime, timezone
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import LongTable, Paragraph, SimpleDocTemplate, Spacer, TableStyle


def _flatten(payload: dict, prefix: str = "") -> list[tuple[str, str]]:
    rows = []
    for key, value in payload.items():
        path = f"{prefix}.{key}" if prefix else str(key)
        if isinstance(value, dict):
            if value:
                rows.extend(_flatten(value, path))
            else:
                rows.append((path, "{}"))
        elif isinstance(value, list) and value and all(isinstance(item, dict) for item in value):
            for index, item in enumerate(value):
                rows.extend(_flatten(item, f"{path}[{index}]"))
        elif isinstance(value, (dict, list)):
            rows.append((path, json.dumps(value, ensure_ascii=False, default=str)))
        else:
            rows.append((path, str(value)))
    return rows


def _flatten_for_pdf(payload: dict, prefix: str = "") -> list[tuple[str, str]]:
    """Flatten report data while keeping long scalar series compact in PDF tables."""
    rows = []
    for key, value in payload.items():
        path = f"{prefix}.{key}" if prefix else str(key)
        if isinstance(value, dict):
            if value:
                rows.extend(_flatten_for_pdf(value, path))
            else:
                rows.append((path, "{}"))
        elif isinstance(value, list) and value and all(isinstance(item, dict) for item in value):
            for index, item in enumerate(value):
                rows.extend(_flatten_for_pdf(item, f"{path}[{index}]"))
        elif isinstance(value, list) and len(value) > 20:
            preview = {
                "observation_count": len(value),
                "first_values": value[:3],
                "last_values": value[-3:],
            }
            rows.append((path, json.dumps(preview, ensure_ascii=False, default=str)))
        elif isinstance(value, (dict, list)):
            rows.append((path, json.dumps(value, ensure_ascii=False, default=str)))
        else:
            rows.append((path, str(value)))
    return rows


def build_report(payload: dict, format: str = "pdf") -> tuple[bytes, str]:
    rows = _flatten(payload)
    if format == "json":
        return json.dumps(payload, indent=2, ensure_ascii=False, default=str).encode(), "application/json"
    if format == "csv":
        out = io.StringIO()
        writer = csv.writer(out)
        writer.writerow(["section_or_field", "executed_result"])
        writer.writerows(rows)
        return out.getvalue().encode(), "text/csv"
    if format != "pdf":
        raise ValueError("format must be pdf, csv or json")

    pdf_rows = _flatten_for_pdf(payload)
    buffer = io.BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=14 * mm,
        leftMargin=14 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
        title="Institutional Monte Carlo Research Report",
        author="Institutional Monte Carlo",
    )
    styles = getSampleStyleSheet()
    title = str(payload.get("report_type", "Institutional Monte Carlo Analytical Report")).replace("_", " ").title()
    story = [
        Paragraph(escape(title), styles["Title"]),
        Spacer(1, 3 * mm),
        Paragraph(
            escape(str(payload.get("generated_at_utc", datetime.now(timezone.utc).isoformat()))),
            styles["Normal"],
        ),
        Spacer(1, 5 * mm),
    ]
    table_rows = [
        [
            Paragraph("<b>Section / field</b>", styles["BodyText"]),
            Paragraph("<b>Executed result</b>", styles["BodyText"]),
        ]
    ]
    for field, value in pdf_rows:
        table_rows.append(
            [
                Paragraph(escape(field), styles["BodyText"]),
                Paragraph(escape(value), styles["BodyText"]),
            ]
        )
    table = LongTable(table_rows, colWidths=[52 * mm, 120 * mm], repeatRows=1, splitByRow=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#292929")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#9A9A91")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("FONTSIZE", (0, 0), (-1, -1), 7),
                ("LEADING", (0, 0), (-1, -1), 9),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F4F4F1")]),
            ]
        )
    )
    story.append(table)
    document.build(story)
    return buffer.getvalue(), "application/pdf"
