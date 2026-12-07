# Project 8: Django Fundamentals & Admin

Open this directory as its own VS Code workspace (`code -n .`). `netpulse_django` is the project: it owns settings, SQLite configuration and the root URL map. `devices` is the app: it owns the model, migrations, Admin and inventory workflow. This lab does not use any earlier NetPulse database or service.

## First run

From this directory, check `python --version` (tested with Python 3.12.3). Create an environment with `python -m venv .venv`. On Linux activate it with `source .venv/bin/activate`; on Windows PowerShell use `.\.venv\Scripts\Activate.ps1`.

```console
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py check
python manage.py showmigrations devices
python manage.py test devices
```

The initial migration creates the Device table in this project's `db.sqlite3`. After intentional model edits, run `python manage.py makemigrations devices`, review the migration and run `python manage.py migrate`. `python manage.py makemigrations --check --dry-run` detects unrecorded model changes.

## Django Admin

Run `python manage.py createsuperuser` interactively and type your chosen credentials into your own terminal. Do not share passwords or commit the database. Start `python manage.py runserver 127.0.0.1:8085` and sign in at <http://127.0.0.1:8085/admin/>. Under Devices use **Add** to create, **Change** to browse, and click a device to edit or delete it. Search by ID, name or IP and narrow results using the type/status sidebar. Adding manual records changes dashboard totals. This is a local development application: unless you set a private `DJANGO_SECRET_KEY` environment variable, restarting the server requires a new login. Your account and devices persist.

## Dashboard and inventory

Open <http://127.0.0.1:8085/> for total, online, offline and distinct location counts; <http://127.0.0.1:8085/devices/> lists the records. Search by name, ID, IP or location. Type and status narrow the search together. **Clear filters** returns to the full inventory. **Add Device** opens the default Admin form after login; public views never write to SQLite.

MTV request flow: browser GET -> project/app URL map -> view -> Device model/queryset -> SQLite -> context -> Django template -> HTML response. The templates extend a shared base; filters are parameterized by Django's ORM and displayed text is escaped by the template engine.

## Seed and verify

```console
python manage.py seed_devices
python manage.py seed_devices
python manage.py check
python manage.py test
```

Starting empty, the first run creates 15 devices and the second creates 0 (15 existing). Expect 15 devices, 11 online, 4 offline and 5 locations; each type has 5 devices. Existing records, including edited devices with a reserved demo ID, are not overwritten. Tests use a separate temporary database.

## ORM practice

Run `python manage.py shell` and try:

```python
from devices.models import Device
Device.objects.all()                              # SELECT rows
Device.objects.count()                            # SELECT COUNT(*)
Device.objects.filter(status='Offline')           # WHERE status = ...
Device.objects.filter(device_type='Router')
Device.objects.filter(location='Chennai')
Device.objects.filter(device_name__icontains='edge')  # case-insensitive substring
```

## Evidence checklist

1. Sign in at `/admin/`; capture Devices with Add and Change visible. Click Add and capture the Device form. No need to save a new device to demonstrate the link.
2. Capture `/` with the four seeded totals.
3. On `/devices/`, search `Bengaluru`, select Switch and Offline, then apply: only `SW-02` should remain. Capture the selected filters and row together.
4. Capture both seed outputs and `python manage.py test` ending in `OK`. Do not submit passwords, your virtual environment, or the database.
