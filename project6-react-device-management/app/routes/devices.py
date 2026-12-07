import structlog
from fastapi import APIRouter, Depends, Query, status

from app.db.dependencies import get_device_service
from app.models import (
    AlertResponse,
    DeviceCreate,
    DeviceResponse,
    DeviceStatus,
    DeviceSummary,
    DeviceType,
    ProbeResult,
    StatusUpdate,
)
from app.services.device_service import DeviceService
from app.services.probe import simulate_device_probe

router = APIRouter()
logger = structlog.get_logger("netpulse.routes")

NOT_FOUND = {404: {"description": "Device not found"}}
CONFLICT = {409: {"description": "Device with this device_id already exists"}}


@router.post(
    "/devices",
    response_model=DeviceResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["devices"],
    responses=CONFLICT,
)
def register_device(payload: DeviceCreate, service: DeviceService = Depends(get_device_service)):
    logger.info("device_registration_requested", device_id=payload.device_id)
    return service.register(payload)


@router.get("/devices", response_model=list[DeviceResponse], tags=["devices"])
def list_devices(
    status: DeviceStatus | None = None,
    device_type: DeviceType | None = None,
    search: str | None = None,
    limit: int | None = Query(default=None, ge=1, le=100),
    offset: int | None = Query(default=None, ge=0),
    service: DeviceService = Depends(get_device_service),
):
    return service.list(status=status, device_type=device_type, search=search, limit=limit, offset=offset)


# Must be declared before /devices/{device_id} so "summary" is not treated as an ID.
@router.get("/devices/summary", response_model=DeviceSummary, tags=["devices"])
def device_summary(service: DeviceService = Depends(get_device_service)):
    return service.get_device_summary()


@router.get(
    "/devices/{device_id}",
    response_model=DeviceResponse,
    tags=["devices"],
    responses=NOT_FOUND,
)
def get_device(device_id: str, service: DeviceService = Depends(get_device_service)):
    return service.get(device_id)


# Sync dependency runs in the thread pool, so the blocking DB lookup stays off the event loop.
def existing_device_id(device_id: str, service: DeviceService = Depends(get_device_service)) -> str:
    return service.get(device_id).device_id


@router.get(
    "/devices/{device_id}/probe",
    response_model=ProbeResult,
    tags=["devices"],
    responses=NOT_FOUND,
)
async def probe_device(device_id: str = Depends(existing_device_id)):
    return await simulate_device_probe(device_id)


@router.patch(
    "/devices/{device_id}/status",
    response_model=DeviceResponse,
    tags=["devices"],
    responses=NOT_FOUND,
)
def update_device_status(
    device_id: str,
    payload: StatusUpdate,
    service: DeviceService = Depends(get_device_service),
):
    return service.update_status(device_id, payload.status)


@router.get("/alerts", response_model=list[AlertResponse], tags=["alerts"])
def list_alerts(service: DeviceService = Depends(get_device_service)):
    return service.list_alerts()
