from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from app.routes import devices

DASHBOARD_DIR = Path(__file__).parent / "dashboard"

app = FastAPI(
    title="NetPulse",
    description="Layered device-monitoring API with in-memory storage and offline alerts.",
    version="1.0.0",
)

app.include_router(devices.router)


@app.get("/health", tags=["health"])
def health() -> dict[str, str]:
    return {"status": "ok"}


# Dashboard is mounted outside the OpenAPI schema so /docs still lists exactly six endpoints.
app.mount("/dashboard", StaticFiles(directory=DASHBOARD_DIR, html=True), name="dashboard")


@app.get("/", include_in_schema=False)
def root() -> RedirectResponse:
    return RedirectResponse(url="/dashboard/")
