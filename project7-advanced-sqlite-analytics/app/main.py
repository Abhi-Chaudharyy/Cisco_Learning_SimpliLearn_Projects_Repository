from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

import structlog
from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from app.db.database import create_tables
from app.logging_config import configure_logging
from app.middleware.request_id import request_id_middleware
from app.routes import analytics, devices
from app.services.device_service import DeviceAlreadyExistsError, DeviceNotFoundError

configure_logging()
logger = structlog.get_logger("netpulse.errors")

DASHBOARD_DIR = Path(__file__).parent / "dashboard"


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    create_tables()
    yield


app = FastAPI(
    title="NetPulse",
    description="Layered device-monitoring API with SQLite persistence, offline alerts and request tracing.",
    version="4.0.0",
    lifespan=lifespan,
)

app.middleware("http")(request_id_middleware)
app.include_router(devices.router)
app.include_router(analytics.router)


@app.exception_handler(DeviceAlreadyExistsError)
async def device_already_exists_handler(request: Request, exc: DeviceAlreadyExistsError) -> JSONResponse:
    logger.warning("device_already_exists", error_type=type(exc).__name__, device_id=exc.device_id)
    return JSONResponse(status_code=status.HTTP_409_CONFLICT, content={"detail": str(exc)})


@app.exception_handler(DeviceNotFoundError)
async def device_not_found_handler(request: Request, exc: DeviceNotFoundError) -> JSONResponse:
    logger.warning("device_not_found", error_type=type(exc).__name__, device_id=exc.device_id)
    return JSONResponse(status_code=status.HTTP_404_NOT_FOUND, content={"detail": str(exc)})


@app.get("/health", tags=["health"])
def health() -> dict[str, str]:
    return {"status": "ok"}


# Dashboard is mounted outside the OpenAPI schema so /docs lists only API endpoints.
app.mount("/dashboard", StaticFiles(directory=DASHBOARD_DIR, html=True), name="dashboard")


@app.get("/", include_in_schema=False)
def root() -> RedirectResponse:
    return RedirectResponse(url="/dashboard/")
