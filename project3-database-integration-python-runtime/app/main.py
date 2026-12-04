from pathlib import Path

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from app.routes import devices
from app.services.device_service import DeviceAlreadyExistsError, DeviceNotFoundError

DASHBOARD_DIR = Path(__file__).parent / "dashboard"

app = FastAPI(
    title="NetPulse",
    description="Layered device-monitoring API with in-memory storage and offline alerts.",
    version="1.0.0",
)

app.include_router(devices.router)


@app.exception_handler(DeviceAlreadyExistsError)
async def device_already_exists_handler(request: Request, exc: DeviceAlreadyExistsError) -> JSONResponse:
    return JSONResponse(status_code=status.HTTP_409_CONFLICT, content={"detail": str(exc)})


@app.exception_handler(DeviceNotFoundError)
async def device_not_found_handler(request: Request, exc: DeviceNotFoundError) -> JSONResponse:
    return JSONResponse(status_code=status.HTTP_404_NOT_FOUND, content={"detail": str(exc)})


@app.get("/health", tags=["health"])
def health() -> dict[str, str]:
    return {"status": "ok"}


# Dashboard is mounted outside the OpenAPI schema so /docs lists only API endpoints.
app.mount("/dashboard", StaticFiles(directory=DASHBOARD_DIR, html=True), name="dashboard")


@app.get("/", include_in_schema=False)
def root() -> RedirectResponse:
    return RedirectResponse(url="/dashboard/")
