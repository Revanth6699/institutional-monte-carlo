import time
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.api.routes import data, health, models, pricing, reports, risk, simulations, telemetry
from backend.config.settings import settings
from backend.telemetry.logging import configure_logging
from backend.telemetry.metrics import metrics

configure_logging()
app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="Multi-asset regime-aware Monte Carlo risk and derivatives pricing platform",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[x.strip() for x in settings.cors_origins.split(",")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_context(request: Request, call_next):
    rid = request.headers.get("x-request-id", str(uuid4()))
    start = time.perf_counter()
    try:
        response = await call_next(request)
        response.headers["X-Request-ID"] = rid
        return response
    finally:
        metrics.record(request.url.path, time.perf_counter() - start)


@app.exception_handler(Exception)
async def unhandled(request, exc):
    return JSONResponse(
        status_code=500,
        content={"error": "internal_error", "message": str(exc), "request_id": request.headers.get("x-request-id")},
    )


app.include_router(health.router)
app.include_router(data.router, prefix=settings.api_prefix)
app.include_router(models.router, prefix=settings.api_prefix)
app.include_router(simulations.router, prefix=settings.api_prefix)
app.include_router(pricing.router, prefix=settings.api_prefix)
app.include_router(risk.router, prefix=settings.api_prefix)
app.include_router(telemetry.router, prefix=settings.api_prefix)
app.include_router(reports.router, prefix=settings.api_prefix)
