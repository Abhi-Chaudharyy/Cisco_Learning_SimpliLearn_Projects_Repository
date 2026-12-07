# Project 6: NetPulse - React Device Management

Continues the project 5 FastAPI, SQLite and React application. The dashboard adds device registration and server-side search, status and type filters. Summary cards always reflect the full inventory. There are no pagination or status-editing controls.

## Backend

From this directory on Linux or macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest tests/ -q
python -m uvicorn app.main:app --reload
```

On Windows, activate with `.\.venv\Scripts\Activate.ps1`. The SQLite database is `netpulse.db` in the directory where the backend starts and is ignored by Git. The local project 5 database was copied into project 6 when this continuation was created; they are now separate databases. On another machine, copy your existing database into this directory before starting the server, or run `python scripts/seed_devices.py` to add the demo devices. The seed does not overwrite existing devices.

Swagger: http://127.0.0.1:8000/docs. `POST /devices` requires `device_id`, `name`, `device_type` (`router`, `switch`, or `server`) and an IPv4 `ip_address`. `status` is optional and defaults to `online`. Duplicate device IDs return 409. `GET /devices` supports case-insensitive name search, status, device_type, limit and offset, including combined filters.

## Dashboard

In a second terminal:

```bash
cd frontend
npm install
npm run build
npm run dev
```

Open the displayed Vite URL. The proxy uses `http://127.0.0.1:8000` by default. To run alongside project 5, start the project 6 backend on port 8001 with `python -m uvicorn app.main:app --port 8001`, then start Vite with `VITE_API_TARGET=http://127.0.0.1:8001 npm run dev -- --port 5174`. In PowerShell, set `$env:VITE_API_TARGET='http://127.0.0.1:8001'` before running `npm run dev -- --port 5174`.

Use Add Device to register a device; a successful registration refreshes the inventory and counts. Search and filters can be combined, and Clear Filters restores the full list. The API continues to provide request IDs, structured logs and the original endpoints.
