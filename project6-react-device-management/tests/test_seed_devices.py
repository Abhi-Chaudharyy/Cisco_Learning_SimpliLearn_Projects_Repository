from app.models import DeviceCreate
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from app.services.device_service import DeviceService
from scripts.seed_devices import DEMO_DEVICES, seed_devices


def test_seed_is_idempotent_and_preserves_existing_devices(session_factory):
    with session_factory.begin() as session:
        service = DeviceService(SQLAlchemyDeviceRepository(session))
        service.register(DeviceCreate(device_id="existing-uuid-style-id", name="Original",
                                      device_type="router", ip_address="192.168.1.1", status="online"))
        assert seed_devices(session) == (15, 0)
    with session_factory.begin() as session:
        assert seed_devices(session) == (0, 15)
        devices = DeviceService(SQLAlchemyDeviceRepository(session)).list()
        assert len(devices) == 16
        assert next(device for device in devices if device.name == "Original").device_id == "existing-uuid-style-id"
        assert {(device.name, device.device_type.value, device.ip_address, device.status.value)
                for device in devices if device.name != "Original"} == set(DEMO_DEVICES)
        assert sum(device.status.value == "offline" for device in devices) == 4


def test_seed_skips_conflicting_name_or_ip_without_overwriting(session_factory):
    with session_factory.begin() as session:
        service = DeviceService(SQLAlchemyDeviceRepository(session))
        service.register(DeviceCreate(device_id="original", name=DEMO_DEVICES[0][0],
                                      device_type="server", ip_address="10.0.0.1", status="offline"))
        assert seed_devices(session) == (14, 1)
        assert service.get("original").ip_address == "10.0.0.1"
        assert service.get("original").status.value == "offline"