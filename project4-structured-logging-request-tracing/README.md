# Project 3: NetPulse - Database Integration & Python Runtime

Continuation of Project 2. Replaces the in-memory storage with SQLite via SQLAlchemy 2.x, behind the same `DeviceRepository` Protocol. `DeviceService`, routes, exception handlers, summary and probe are unchanged. Data now survives restarts.

## Structure

```
app/
├── main.py                                     # FastAPI app, lifespan create_all, 404/409 handlers, /health
├── models.py                                   # Pydantic API models (unchanged contract)
├── events.py                                   # create_offline_alert()
├── db/database.py                              # engine, Base, SessionLocal, unit_of_work/get_session
├── db/models.py                                # DeviceRow, AlertRow (ORM tables)
├── db/dependencies.py                          # get_device_service: one session + repository per request
├── routes/devices.py                           # HTTP layer (no SQLAlchemy imports)
├── services/device_service.py                  # business rules (no SQLAlchemy imports)
├── services/probe.py                           # simulated async probe
├── repositories/contracts.py                   # DeviceRepository Protocol
├── repositories/device_repository.py           # InMemoryDeviceRepository (kept for unit tests)
├── repositories/sqlalchemy_device_repository.py# SQLAlchemyDeviceRepository (used by the API)
└── dashboard/                                  # static UI
examples/async_probe_demo.py                    # sequential vs concurrent asyncio
examples/sqlite_crud_demo.py                    # Create/Read/Update/Delete on a temp DB
tests/                                          # in-memory + isolated temp-SQLite tests
```

## Transactions

`get_session()` owns the transaction: it commits once after the route finishes, rolls back on any exception and always closes the session. Repositories only `add()`/`flush()`. An online → offline change stages the device status and its alert in the same session, so both are committed together or neither is.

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

## Demos

```bash
python -m examples.async_probe_demo
python -m examples.sqlite_crud_demo
```

## Persistence

Data is stored in `./netpulse.db` (created on startup, relative to the folder you run Uvicorn from). It survives restarts and is git-ignored. Tests use a fresh temporary SQLite file each and never touch `netpulse.db`.

## Runtime note: ASGI, Uvicorn and FastAPI

- **Uvicorn** is the ASGI *server*: it accepts HTTP connections and runs the event loop.
- **FastAPI** is the ASGI *application*: Uvicorn calls it for each request.
- **ASGI** lets endpoints be `async`, so the simulated probe can `await asyncio.sleep()` while the loop serves other requests.
- SQLAlchemy here is **synchronous**. Blocking calls must not run on the event loop, so DB routes are plain `def` (FastAPI runs them in a thread pool). The async probe route does its device lookup in a sync dependency for the same reason.
- The older **WSGI** interface (Flask, classic Django) is synchronous: one request occupies a worker until it returns, with no native `await`.
