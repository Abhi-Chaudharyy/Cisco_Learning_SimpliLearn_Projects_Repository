from datetime import datetime

import pytest
from fastapi.testclient import TestClient

from app.db.database import get_session
from app.db.models import AlertRow, DeviceRow
from app.main import app
from app.repositories.analytics import get_analytics


def test_empty(session_factory):
    with session_factory() as session:
        result = get_analytics(session)
        assert result.total_devices == result.total_alerts == 0
        assert result.repeated_devices == result.latest_alerts == result.alerts_per_device == []
        assert all(group.online == group.offline == 0 for group in result.by_type)


@pytest.fixture
def analytics(session_factory):
    with session_factory.begin() as session:
        for key, kind, status in [('one', 'router', 'online'), ('two', 'router', 'offline'), ('three', 'switch', 'online')]:
            session.add(DeviceRow(device_id=key, name=key.title(), device_type=kind, ip_address='127.0.0.1', status=status))
        session.flush()
        for key, day in [('one', 2), ('one', 2), ('one', 1), ('two', 1)]:
            session.add(AlertRow(device_id=key, timestamp=datetime(2026, 1, day), message=key))

    def isolated_session():
        with session_factory() as session:
            yield session

    app.dependency_overrides[get_session] = isolated_session
    try:
        response = TestClient(app).get('/analytics/devices')
    finally:
        del app.dependency_overrides[get_session]
    assert response.status_code == 200
    return response.json()


def test_groups(analytics):
    assert (analytics['total_devices'], analytics['online'], analytics['offline'], analytics['total_alerts']) == (3, 2, 1, 4)
    assert [(row['device_type'], row['online'], row['offline']) for row in analytics['by_type']] == [
        ('router', 1, 1), ('switch', 1, 0), ('server', 0, 0)]


def test_join_and_having(analytics):
    assert [(row['name'], row['alert_count']) for row in analytics['alerts_per_device']] == [('One', 3), ('Two', 1), ('Three', 0)]
    assert analytics['repeated_devices'] == analytics['alerts_per_device'][:1]


def test_latest_alerts(analytics):
    assert [(row['name'], row['id']) for row in analytics['latest_alerts']] == [('One', 2), ('Two', 4)]