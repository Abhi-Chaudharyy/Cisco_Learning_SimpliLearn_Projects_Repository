# Project 5: NetPulse - Advanced FastAPI & React Dashboard

Continuation of project 4's FastAPI, SQLite, structured logging and request tracing implementation, with list filters and a React inventory dashboard. Project 5 initially contained only a README, so the project 4 application and tests were carried forward; there was no existing project 5 frontend or database to migrate.

## Backend

Run from this project directory on Linux or macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/seed_devices.py
python scripts/seed_devices.py
python -m pytest -q
python -m uvicorn app.main:app --reload
```

On Windows, activate with `.\.venv\Scripts\Activate.ps1`. The SQLite database is `./netpulse.db` relative to the backend working directory. The seed uses the existing device creation contract, generates string UUIDs for new IDs, and skips a demo row when its name or IP already exists. It never updates or deletes existing records. Run it from the project root.

`GET /devices` returns a JSON list and accepts `status`, `device_type`, case-insensitive name `search`, `limit` (1-100), and `offset` (0 or greater). Results are sorted by ID. With neither pagination parameter all matches are returned; with only offset the default page size is 50. Logging and `X-Request-ID` remain available from project 4. Swagger: http://127.0.0.1:8000/docs.

## React Dashboard

In a second terminal:

```bash
cd frontend
npm install
npm run build
npm run dev
```

Open the Vite URL printed in the terminal. Vite proxies `/devices` and Swagger to FastAPI on `127.0.0.1:8000`; keep the backend running. The dashboard reads SQLite-backed API data on load and refresh. The previous static dashboard remains at http://127.0.0.1:8000/dashboard/.

The 15 seeded rows contain 11 online and 4 offline devices. Totals include any existing records and may differ. The database, virtual environment, build output and `node_modules` are ignored by Git.
