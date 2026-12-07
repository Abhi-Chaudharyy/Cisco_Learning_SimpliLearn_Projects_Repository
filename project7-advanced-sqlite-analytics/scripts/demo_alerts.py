import argparse
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path


MESSAGES = tuple(f'[DEMO:NetPulse:HandsOn07:{number}] {label}' for number, label in enumerate((
    'Probe timeout', 'Repeated probe timeout', 'Interface flap', 'Latency threshold exceeded',
), start=1))


def update_demo(path: Path, cleanup: bool = False):
    path = path.resolve(strict=True)
    with closing(sqlite3.connect(path.as_uri() + '?mode=rw', uri=True)) as database:
        database.execute('PRAGMA foreign_keys=ON')
        devices = [row[0] for row in database.execute(
            "SELECT device_id FROM devices ORDER BY device_id != 'RTR-103', device_type != 'router', name, device_id LIMIT 3"
        )]
        database.execute('SELECT id, device_id, message, timestamp FROM alerts LIMIT 0')
        if not devices and not cleanup:
            raise ValueError('Register a device before seeding alerts.')
        backup = path.with_name(f'{path.stem}.before-demo-{datetime.now(timezone.utc):%Y%m%dT%H%M%S%fZ}.db')
        backup.touch(exist_ok=False)
        with closing(sqlite3.connect(backup)) as snapshot:
            database.backup(snapshot)
        with database:
            database.execute('BEGIN IMMEDIATE')
            for index, message in enumerate(MESSAGES):
                if cleanup:
                    database.execute('DELETE FROM alerts WHERE message = ?', (message,))
                elif not database.execute('SELECT 1 FROM alerts WHERE message = ?', (message,)).fetchone():
                    device_id = devices[max(0, index - 1) % len(devices)]
                    timestamp = datetime.now(timezone.utc).replace(tzinfo=None).isoformat(' ')
                    database.execute('INSERT INTO alerts(device_id, message, timestamp) VALUES (?, ?, ?)',
                                     (device_id, message, timestamp))
            ids = [row[0] for row in database.execute(
                'SELECT id FROM alerts WHERE message IN (?, ?, ?, ?) ORDER BY id', MESSAGES)]
        return backup, ids


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Back up SQLite and manage only the four Hands-on 7 demo alerts.')
    parser.add_argument('--db', type=Path, default=Path('netpulse.db'))
    parser.add_argument('--cleanup', action='store_true')
    args = parser.parse_args()
    backup_path, demo_ids = update_demo(args.db, args.cleanup)
    print(f'Backup: {backup_path}\nDemo alert IDs: {demo_ids}')