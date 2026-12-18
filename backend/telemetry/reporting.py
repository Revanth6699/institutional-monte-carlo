from __future__ import annotations

import csv
import io
import json
from datetime import datetime, timezone

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def build_report(payload: dict, format: str = "pdf") -> tuple[bytes, str]:
    if format == "json":
        return json.dumps(payload, indent=2, default=str).encode(), "application/json"
    if format == "csv":
        out = io.StringIO()
        w = csv.writer(out)
        w.writerow(["field", "value"])
        for k, v in payload.items():
            w.writerow([k, json.dumps(v, default=str)])
        return out.getvalue().encode(), "text/csv"
    if format != "pdf":
        raise ValueError("format must be pdf, csv or json")
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=A4, rightMargin=16 * mm, leftMargin=16 * mm, topMargin=16 * mm, bottomMargin=16 * mm
    )
    styles = getSampleStyleSheet()
    story = [
        Paragraph("Institutional Monte Carlo — Analytical Report", styles["Title"]),
        Spacer(1, 5 * mm),
        Paragraph(f"Generated {datetime.now(timezone.utc).isoformat()}", styles["Normal"]),
        Spacer(1, 5 * mm),
    ]
    rows = [["Field", "Executed result"]]
    for k, v in payload.items():
        rows.append([str(k), json.dumps(v, default=str)[:1200]])
    table = Table(rows, colWidths=[42 * mm, 130 * mm], repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#10283a")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#9aaab8")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("FONTSIZE", (0, 0), (-1, -1), 7),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#eef3f7")]),
            ]
        )
    )
    story.append(table)
    doc.build(story)
    return buf.getvalue(), "application/pdf"
