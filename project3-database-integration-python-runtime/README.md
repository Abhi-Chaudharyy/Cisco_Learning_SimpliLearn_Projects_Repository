# Project 2: NetPulse - Python Backend Fundamentals

Continuation of Project 1. Adds a typed repository Protocol, a collection-based device summary, centralized domain-error handlers, a simulated async probe and a sequential-vs-concurrent asyncio demo.

## Structure

```
app/
├── main.py                           # FastAPI app, /health, 404/409 exception handlers, dashboard mount
├── models.py                         # Pydantic models + IPv4 validation, DeviceSummary, ProbeResult
├── events.py                         # create_offline_alert()
├── routes/devices.py                 # HTTP layer (no try/except; errors handled in main.py)
├── services/device_service.py        # business rules, status transitions, get_device_summary()
├── services/probe.py                 # simulate_device_probe() (asyncio.sleep only)
├── repositories/contracts.py         # DeviceRepository Protocol
├── repositories/device_repository.py # InMemoryDeviceRepository (dict/list)
└── dashboard/                        # static UI (index.html, styles.css, app.js)
examples/async_probe_demo.py          # sequential vs asyncio.gather timing
tests/
```

## Endpoints

| Method | Path | Notes |
|---|---|---|
| POST | /devices | 201, 409 duplicate, 422 invalid |
| GET | /devices | |
| GET | /devices/summary | totals + sorted unique device types |
| GET | /devices/{device_id} | 404 if missing |
| GET | /devices/{device_id}/probe | simulated, no status/alert change |
| PATCH | /devices/{device_id}/status | online → offline creates one alert |
| GET | /alerts | |
| GET | /health | `{"status": "ok"}` |

## Run

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

- Dashboard: http://127.0.0.1:8000/
- Swagger UI: http://127.0.0.1:8000/docs
- OpenAPI: http://127.0.0.1:8000/openapi.json

## Test

```bash
python -m pytest -q
```

## Async demo

```bash
python -m examples.async_probe_demo
```

## Note: in-memory data resets on restart

Devices and alerts live only in `InMemoryDeviceRepository` (a dict and a list). Restarting Uvicorn, including an auto-reload after a file save, clears all data. This is expected; persistence arrives in Hands-on 3.
