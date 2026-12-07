import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path

import pytest

from app.db.models import AlertRow, DeviceRow
from scripts.demo_alerts import update_demo


def test_seed_repeat_and_cleanup(session_factory):
    with session_factory.begin() as session:
        path = Path(session.get_bind().url.database)
        session.add(DeviceRow(device_id='real', name='Real', device_type='router', ip_address='127.0.0.1', status='offline'))
        session.flush()
        session.add(AlertRow(device_id='real', message='[DEMO] learner alert', timestamp=datetime.now()))
    backup, ids = update_demo(path)
    with closing(sqlite3.connect(backup)) as snapshot:
        assert snapshot.execute('select count(*) from alerts').fetchone() == (1,)
    assert len(ids) == 4
    assert update_demo(path)[1] == ids
    assert update_demo(path, cleanup=True)[1] == []
    with session_factory() as session:
        assert session.query(AlertRow).one().message == '[DEMO] learner alert'
        assert session.get(DeviceRow, 'real').status == 'offline'


def test_seed_without_devices(session_factory):
    with session_factory() as session:
        with pytest.raises(ValueError, match='Register a device'):
            update_demo(Path(session.get_bind().url.database))
        assert session.query(AlertRow).count() == 0