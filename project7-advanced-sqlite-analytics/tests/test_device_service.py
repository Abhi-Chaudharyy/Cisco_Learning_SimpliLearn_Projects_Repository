import pytest

from app.models import DeviceCreate, DeviceStatus, DeviceType
from app.repositories.device_repository import InMemoryDeviceRepository
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
    DeviceService,
    DEFAULT_PAGE_SIZE,
)


@pytest.fixture
def repository() -> InMemoryDeviceRepository:
    return InMemoryDeviceRepository()


@pytest.fixture
def service(repository: InMemoryDeviceRepository) -> DeviceService:
    return DeviceService(repository)


def make_device(device_id: str = "RTR-101", status: DeviceStatus = DeviceStatus.ONLINE) -> DeviceCreate:
    return DeviceCreate(
        device_id=device_id,
        name="Branch Router",
        device_type=DeviceType.ROUTER,
        ip_address="192.168.10.1",
        status=status,
    )


def test_register_device(service: DeviceService):
    device = service.register(make_device())

    assert device.device_id == "RTR-101"
    assert device.status == DeviceStatus.ONLINE
    assert [d.device_id for d in service.list()] == ["RTR-101"]


def test_offset_without_limit_uses_default_page_size(service: DeviceService):
    for number in range(DEFAULT_PAGE_SIZE + 5):
        service.register(make_device(device_id=f"device-{number:03d}"))

    assert len(service.list()) == DEFAULT_PAGE_SIZE + 5
    assert len(service.list(offset=0)) == DEFAULT_PAGE_SIZE
    assert service.list(offset=2)[0].device_id == "device-002"


def test_register_duplicate_raises(service: DeviceService):
    service.register(make_device())

    with pytest.raises(DeviceAlreadyExistsError):
        service.register(make_device())


def test_missing_device_raises(service: DeviceService):
    with pytest.raises(DeviceNotFoundError):
        service.get("UNKNOWN")
    with pytest.raises(DeviceNotFoundError):
        service.update_status("UNKNOWN", DeviceStatus.OFFLINE)


def test_initial_offline_registration_creates_no_alert(service: DeviceService):
    service.register(make_device(status=DeviceStatus.OFFLINE))

    assert service.list_alerts() == []


def test_online_to_offline_creates_one_alert(service: DeviceService):
    service.register(make_device())

    updated = service.update_status("RTR-101", DeviceStatus.OFFLINE)

    alerts = service.list_alerts()
    assert updated.status == DeviceStatus.OFFLINE
    assert len(alerts) == 1
    assert alerts[0].device_id == "RTR-101"


def test_repeated_offline_keeps_single_alert(service: DeviceService):
    service.register(make_device())

    service.update_status("RTR-101", DeviceStatus.OFFLINE)
    service.update_status("RTR-101", DeviceStatus.OFFLINE)

    assert len(service.list_alerts()) == 1
