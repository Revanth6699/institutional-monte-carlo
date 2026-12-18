from typing import Any, Literal

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict

from backend.telemetry.reporting import build_report

router = APIRouter(prefix="/reports", tags=["reports"])


class ReportRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    payload: dict[str, Any]
    format: Literal["pdf", "csv", "json"] = "pdf"


@router.post("/generate")
def generate(req: ReportRequest):
    try:
        body, mime = build_report(req.payload, req.format)
        ext = req.format
        return Response(
            content=body,
            media_type=mime,
            headers={"Content-Disposition": f"attachment; filename=quantitative-report.{ext}"},
        )
    except Exception as e:
        raise HTTPException(400, str(e))
