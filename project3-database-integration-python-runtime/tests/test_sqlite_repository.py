from collections.abc import Callable
from typing import TypeVar

import pytest
from sqlalchemy.orm import Session, sessionmaker

from app.db.database import unit_of_work
from app.models import DeviceCreate, DeviceStatus, DeviceType
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
    DeviceService,
)

T = TypeVar("T")


def in_transaction(factory: sessionmaker[Session], action: Callable[[DeviceService], T]) -> T:
    """Run one action inside the same unit of work the API uses, then commit."""
    uow = unit_of_work(factory)
    session = next(uow)
    try:
        result = action(DeviceService(SQLAlchemyDeviceRepository(session)))
    except Exception as exc:
        with pytest.raises(type(exc)):
            uow.throw(exc)
        raise
    with pytest.raises(StopIteration):
        next(uow)
    return result


def make_device(device_id: str = "RTR-101", device_type: DeviceType = DeviceType.ROUTER,
                ip: str = "192.168.10.1", status: DeviceStatus = DeviceStatus.ONLINE) -> DeviceCreate:
    return DeviceCreate(device_id=device_id, name=device_id, device_type=device_type, ip_address=ip, status=status)


def test_create_read_update(session_factory):
    in_transaction(session_factory, lambda s: s.register(make_device()))

    device = in_transaction(session_factory, lambda s: s.get("RTR-101"))
    assert device.device_type == DeviceType.ROUTER
    assert device.ip_address == "192.168.10.1"

    in_transaction(session_factory, lambda s: s.update_status("RTR-101", DeviceStatus.OFFLINE))
    assert in_transaction(session_factory, lambda s: s.get("RTR-101")).status == DeviceStatus.OFFLINE


def test_summary_from_sqlite(session_factory):
    in_transaction(session_factory, lambda s: s.register(make_device()))
    in_transaction(session_factory, lambda s: s.register(make_device("SW-102", DeviceType.SWITCH, "192.168.10.2")))
    in_transaction(session_factory, lambda s: s.update_status("RTR-101", DeviceStatus.OFFLINE))

    summary = in_transaction(session_factory, lambda s: s.get_device_summary())

    assert summary.total_devices == 2
    assert summary.online_count == 1
    assert summary.offline_count == 1
    assert summary.device_types == ["router", "switch"]


def test_duplicate_device_raises(session_factory):
    in_transaction(session_factory, lambda s: s.register(make_device()))

    with pytest.raises(DeviceAlreadyExistsError):
        in_transaction(session_factory, lambda s: s.register(make_device()))


def test_missing_device_raises(session_factory):
    with pytest.raises(DeviceNotFoundError):
        in_transaction(session_factory, lambda s: s.get("NOPE"))
    with pytest.raises(DeviceNotFoundError):
        in_transaction(session_factory, lambda s: s.update_status("NOPE", DeviceStatus.OFFLINE))


def test_online_to_offline_creates_one_alert(session_factory):
    in_transaction(session_factory, lambda s: s.register(make_device()))
    in_transaction(session_factory, lambda s: s.update_status("RTR-101", DeviceStatus.OFFLINE))

    alerts = in_transaction(session_factory, lambda s: s.list_alerts())
    assert len(alerts) == 1
    assert alerts[0].device_id == "RTR-101"
    assert alerts[0].timestamp.tzinfo is not None


def test_repeated_offline_creates_no_second_alert(session_factory):
    in_transaction(session_factory, lambda s: s.register(make_device()))
    in_transaction(session_factory, lambda s: s.update_status("RTR-101", DeviceStatus.OFFLINE))
    in_transaction(session_factory, lambda s: s.update_status("RTR-101", DeviceStatus.OFFLINE))

    assert len(in_transaction(session_factory, lambda s: s.list_alerts())) == 1


def test_initial_offline_registration_creates_no_alert(session_factory):
    in_transaction(session_factory, lambda s: s.register(make_device(status=DeviceStatus.OFFLINE)))

    assert in_transaction(session_factory, lambda s: s.list_alerts()) == []


def test_failed_transaction_rolls_back_status_and_alert(session_factory):
    in_transaction(session_factory, lambda s: s.register(make_device()))

    uow = unit_of_work(session_factory)
    session = next(uow)
    DeviceService(SQLAlchemyDeviceRepository(session)).update_status("RTR-101", DeviceStatus.OFFLINE)
    # Status and alert are staged (flushed) but not committed; inject a failure now.
    with pytest.raises(RuntimeError):
        uow.throw(RuntimeError("simulated failure before commit"))

    with session_factory() as fresh:
        repository = SQLAlchemyDeviceRepository(fresh)
        assert repository.get_device("RTR-101").status == DeviceStatus.ONLINE
        assert repository.list_alerts() == []


def test_data_persists_across_sessions(session_factory):
    in_transaction(session_factory, lambda s: s.register(make_device()))
    in_transaction(session_factory, lambda s: s.update_status("RTR-101", DeviceStatus.OFFLINE))

    with session_factory() as fresh:
        repository = SQLAlchemyDeviceRepository(fresh)
        assert [d.device_id for d in repository.list_devices()] == ["RTR-101"]
        assert len(repository.list_alerts()) == 1
