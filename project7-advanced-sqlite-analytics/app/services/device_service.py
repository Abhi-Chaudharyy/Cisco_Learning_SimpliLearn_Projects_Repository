from __future__ import annotations

import structlog

from app.events import create_offline_alert
from app.models import (
    AlertResponse,
    DeviceCreate,
    DeviceResponse,
    DeviceStatus,
    DeviceSummary,
    DeviceType,
)
from app.repositories.contracts import DeviceRepository

logger = structlog.get_logger("netpulse.service")
DEFAULT_PAGE_SIZE = 50


class DeviceAlreadyExistsError(Exception):
    def __init__(self, device_id: str) -> None:
        super().__init__(f"Device '{device_id}' already exists")
        self.device_id = device_id


class DeviceNotFoundError(Exception):
    def __init__(self, device_id: str) -> None:
        super().__init__(f"Device '{device_id}' not found")
        self.device_id = device_id


class DeviceService:
    def __init__(self, repository: DeviceRepository) -> None:
        self._repository = repository

    def register(self, payload: DeviceCreate) -> DeviceResponse:
        if self._repository.get_device(payload.device_id) is not None:
            raise DeviceAlreadyExistsError(payload.device_id)
        device = self._repository.add_device(DeviceResponse(**payload.model_dump()))
        logger.info("device_registered", device_id=device.device_id, device_type=device.device_type.value)
        return device

    def list(
        self,
        status: DeviceStatus | None = None,
        device_type: DeviceType | None = None,
        search: str | None = None,
        limit: int | None = None,
        offset: int | None = None,
    ) -> list[DeviceResponse]:
        devices = sorted(self._repository.list_devices(), key=lambda device: device.device_id)
        if status is not None:
            devices = [device for device in devices if device.status == status]
        if device_type is not None:
            devices = [device for device in devices if device.device_type == device_type]
        if search:
            devices = [device for device in devices if search.casefold() in device.name.casefold()]
        if limit is None and offset is None:
            return devices
        start = offset or 0
        return devices[start:start + (limit if limit is not None else DEFAULT_PAGE_SIZE)]

    def get(self, device_id: str) -> DeviceResponse:
        device = self._repository.get_device(device_id)
        if device is None:
            raise DeviceNotFoundError(device_id)
        return device

    def update_status(self, device_id: str, status: DeviceStatus) -> DeviceResponse:
        previous = self.get(device_id)
        updated = self._repository.update_status(device_id, status)
        if previous.status != status:
            logger.info(
                "device_status_changed",
                device_id=device_id,
                previous_status=previous.status.value,
                new_status=status.value,
            )
        if previous.status == DeviceStatus.ONLINE and status == DeviceStatus.OFFLINE:
            create_offline_alert(self._repository, device_id)
        return updated

    def list_alerts(self) -> list[AlertResponse]:
        return self._repository.list_alerts()

    def get_device_summary(self) -> DeviceSummary:
        devices: list[DeviceResponse] = self._repository.list_devices()
        status_counts: dict[DeviceStatus, int] = {DeviceStatus.ONLINE: 0, DeviceStatus.OFFLINE: 0}
        for device in devices:
            status_counts[device.status] += 1
        unique_types: set[str] = {device.device_type.value for device in devices}
        return DeviceSummary(
            total_devices=len(devices),
            online_count=status_counts[DeviceStatus.ONLINE],
            offline_count=status_counts[DeviceStatus.OFFLINE],
            device_types=sorted(unique_types),
        )
