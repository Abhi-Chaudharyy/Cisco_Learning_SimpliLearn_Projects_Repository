from datetime import datetime

from pydantic import BaseModel
from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session, aliased

from app.db.models import AlertRow, DeviceRow
from app.models import DeviceType


class TypeCounts(BaseModel):
    device_type: DeviceType
    online: int = 0
    offline: int = 0


class DeviceAlerts(BaseModel):
    device_id: str
    name: str
    alert_count: int


class LatestAlert(BaseModel):
    id: int
    device_id: str
    name: str
    message: str
    timestamp: datetime


class DeviceAnalytics(BaseModel):
    total_devices: int
    online: int
    offline: int
    by_type: list[TypeCounts]
    total_alerts: int
    alerts_per_device: list[DeviceAlerts]
    repeated_devices: list[DeviceAlerts]
    latest_alerts: list[LatestAlert]


def get_analytics(session: Session) -> DeviceAnalytics:
    groups = {kind: TypeCounts(device_type=kind) for kind in DeviceType}
    for kind, status, amount in session.execute(select(
        DeviceRow.device_type, DeviceRow.status, func.count()
    ).group_by(DeviceRow.device_type, DeviceRow.status)):
        setattr(groups[kind], status, amount)

    count = func.count(AlertRow.id)
    per_device = select(DeviceRow.device_id, DeviceRow.name, count.label('alert_count')).outerjoin(
        AlertRow
    ).group_by(DeviceRow.device_id, DeviceRow.name).order_by(count.desc(), DeviceRow.device_id)
    newer = aliased(AlertRow)
    has_newer = select(newer.id).where(newer.device_id == AlertRow.device_id, or_(
        newer.timestamp > AlertRow.timestamp,
        and_(newer.timestamp == AlertRow.timestamp, newer.id > AlertRow.id),
    )).exists()
    latest = select(AlertRow.id, AlertRow.device_id, DeviceRow.name, AlertRow.message, AlertRow.timestamp).join(
        DeviceRow
    ).where(~has_newer).order_by(AlertRow.timestamp.desc(), AlertRow.id.desc())
    online = sum(group.online for group in groups.values())
    offline = sum(group.offline for group in groups.values())
    return DeviceAnalytics(
        total_devices=online + offline, online=online, offline=offline, by_type=list(groups.values()),
        total_alerts=session.scalar(select(func.count()).select_from(AlertRow)),
        alerts_per_device=session.execute(per_device).mappings().all(),
        repeated_devices=session.execute(per_device.having(count > 1)).mappings().all(),
        latest_alerts=session.execute(latest).mappings().all(),
    )