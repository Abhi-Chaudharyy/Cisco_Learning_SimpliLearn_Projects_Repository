from fastapi import APIRouter, Depends, HTTPException, status

from app.models import AlertResponse, DeviceCreate, DeviceResponse, StatusUpdate
from app.repositories.device_repository import InMemoryDeviceRepository
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
    DeviceService,
)

router = APIRouter()

# One shared repository so data survives across requests until the process restarts.
_repository = InMemoryDeviceRepository()
_service = DeviceService(_repository)


def get_device_service() -> DeviceService:
    return _service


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
    try:
        return service.register(payload)
    except DeviceAlreadyExistsError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.get("/devices", response_model=list[DeviceResponse], tags=["devices"])
def list_devices(service: DeviceService = Depends(get_device_service)):
    return service.list()


@router.get(
    "/devices/{device_id}",
    response_model=DeviceResponse,
    tags=["devices"],
    responses=NOT_FOUND,
)
def get_device(device_id: str, service: DeviceService = Depends(get_device_service)):
    try:
        return service.get(device_id)
    except DeviceNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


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
    try:
        return service.update_status(device_id, payload.status)
    except DeviceNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/alerts", response_model=list[AlertResponse], tags=["alerts"])
def list_alerts(service: DeviceService = Depends(get_device_service)):
    return service.list_alerts()
