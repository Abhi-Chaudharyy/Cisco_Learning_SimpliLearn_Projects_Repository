from datetime import timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import AlertRow, DeviceRow
from app.models import AlertResponse, DeviceResponse, DeviceStatus


class SQLAlchemyDeviceRepository:
    """SQLite-backed DeviceRepository. Stages writes only; the unit of work commits."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def add_device(self, device: DeviceResponse) -> DeviceResponse:
        row = DeviceRow(**device.model_dump(mode="json"))
        self._session.add(row)
        self._session.flush()
        return self._to_device(row)

    def list_devices(self) -> list[DeviceResponse]:
        rows = self._session.scalars(select(DeviceRow).order_by(DeviceRow.device_id))
        return [self._to_device(row) for row in rows]

    def get_device(self, device_id: str) -> DeviceResponse | None:
        row = self._find_row(device_id)
        return self._to_device(row) if row else None

    def update_status(self, device_id: str, status: DeviceStatus) -> DeviceResponse | None:
        row = self._find_row(device_id)
        if row is None:
            return None
        row.status = status.value
        self._session.flush()
        return self._to_device(row)

    def save_alert(self, alert: AlertResponse) -> AlertResponse:
        row = AlertRow(device_id=alert.device_id, message=alert.message, timestamp=alert.timestamp)
        self._session.add(row)
        self._session.flush()
        return self._to_alert(row)

    def list_alerts(self) -> list[AlertResponse]:
        rows = self._session.scalars(select(AlertRow).order_by(AlertRow.id))
        return [self._to_alert(row) for row in rows]

    def _find_row(self, device_id: str) -> DeviceRow | None:
        return self._session.scalars(select(DeviceRow).where(DeviceRow.device_id == device_id)).first()

    @staticmethod
    def _to_device(row: DeviceRow) -> DeviceResponse:
        return DeviceResponse(
            device_id=row.device_id,
            name=row.name,
            device_type=row.device_type,
            ip_address=row.ip_address,
            status=row.status,
        )

    @staticmethod
    def _to_alert(row: AlertRow) -> AlertResponse:
        # SQLite drops tzinfo; timestamps are always written as UTC.
        timestamp = row.timestamp if row.timestamp.tzinfo else row.timestamp.replace(tzinfo=timezone.utc)
        return AlertResponse(device_id=row.device_id, message=row.message, timestamp=timestamp)
