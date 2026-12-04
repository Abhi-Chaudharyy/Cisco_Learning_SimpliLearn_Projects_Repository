# Project 1: NetPulse - Network Monitoring Architecture

Layered FastAPI device-monitoring API (modular monolith) with in-memory storage, an online-to-offline alert, pytest tests and a small operations dashboard.

## Structure

```
app/
├── main.py                          # FastAPI app, /health, dashboard mount
├── models.py                        # Pydantic models + IPv4 validation
├── events.py                        # create_offline_alert()
├── routes/devices.py                # HTTP layer: endpoints, 404/409 mapping
├── services/device_service.py       # business rules, status transitions
├── repositories/device_repository.py# in-memory dict/list storage
└── dashboard/                       # static UI (index.html, styles.css, app.js)
tests/test_device_service.py
```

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

Data is in memory only and resets whenever the server restarts.
