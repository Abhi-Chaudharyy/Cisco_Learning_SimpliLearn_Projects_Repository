import asyncio

import pytest

from app.models import DeviceCreate, DeviceStatus, DeviceType
from app.repositories.device_repository import InMemoryDeviceRepository
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
    DeviceService,
)
from app.services.probe import simulate_device_probe


@pytest.fixture
def service() -> DeviceService:
    return DeviceService(InMemoryDeviceRepository())


def make_device(device_id: str, device_type: DeviceType, ip: str) -> DeviceCreate:
    return DeviceCreate(device_id=device_id, name=device_id, device_type=device_type, ip_address=ip)


def test_empty_summary(service: DeviceService):
    summary = service.get_device_summary()

    assert summary.total_devices == 0
    assert summary.online_count == 0
    assert summary.offline_count == 0
    assert summary.device_types == []


def test_populated_summary(service: DeviceService):
    service.register(make_device("RTR-101", DeviceType.ROUTER, "192.168.10.1"))
    service.register(make_device("SW-102", DeviceType.SWITCH, "192.168.10.2"))
    service.update_status("RTR-101", DeviceStatus.OFFLINE)

    summary = service.get_device_summary()

    assert summary.total_devices == 2
    assert summary.online_count == 1
    assert summary.offline_count == 1


def test_summary_device_types_are_unique_and_sorted(service: DeviceService):
    service.register(make_device("SW-1", DeviceType.SWITCH, "10.0.0.1"))
    service.register(make_device("RTR-1", DeviceType.ROUTER, "10.0.0.2"))
    service.register(make_device("SW-2", DeviceType.SWITCH, "10.0.0.3"))
    service.register(make_device("SRV-1", DeviceType.SERVER, "10.0.0.4"))

    assert service.get_device_summary().device_types == ["router", "server", "switch"]


def test_duplicate_device_raises_domain_error(service: DeviceService):
    service.register(make_device("RTR-101", DeviceType.ROUTER, "192.168.10.1"))

    with pytest.raises(DeviceAlreadyExistsError):
        service.register(make_device("RTR-101", DeviceType.ROUTER, "192.168.10.1"))


def test_missing_device_raises_domain_error(service: DeviceService):
    with pytest.raises(DeviceNotFoundError):
        service.get("NOPE")


def test_simulated_probe_result():
    result = asyncio.run(simulate_device_probe("RTR-101"))

    assert result == {"device_id": "RTR-101", "reachable": True, "simulated": True}
