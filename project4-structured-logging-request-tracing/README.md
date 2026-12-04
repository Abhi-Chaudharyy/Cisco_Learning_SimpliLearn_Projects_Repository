# Project 4: NetPulse - Structured Logging & Request Tracing

Continuation of Project 3. Adds structlog JSON logs, an `X-Request-ID` correlation ID per request, request-completion timing, safe error logging and a redaction safety net. API contracts, SQLite persistence, the `get_session()` commit/rollback boundary and the online → offline alert rule are unchanged.

## Structure

```
app/
├── main.py                                     # FastAPI app, logging setup, middleware, 404/409 handlers (WARNING logs)
├── logging_config.py                           # configure_logging() once + redact_sensitive processor
├── middleware/request_id.py                    # X-Request-ID bind/return, request_completed, unhandled ERROR
├── models.py                                   # Pydantic API models (unchanged contract)
├── events.py                                   # create_offline_alert() -> offline_alert_created
├── db/database.py                              # engine, Base, SessionLocal, unit_of_work/get_session
├── db/models.py                                # DeviceRow, AlertRow (ORM tables)
├── db/dependencies.py                          # get_device_service: one session + repository per request
├── routes/devices.py                           # device_registration_requested
├── services/device_service.py                  # device_registered, device_status_changed
├── services/probe.py                           # simulated async probe
├── repositories/contracts.py                   # DeviceRepository Protocol
├── repositories/device_repository.py           # InMemoryDeviceRepository (kept for unit tests)
├── repositories/sqlalchemy_device_repository.py# SQLAlchemyDeviceRepository (used by the API)
└── dashboard/                                  # static UI with trace console
examples/                                       # async probe + SQLite CRUD demos
tests/                                          # unit, SQLite, TestClient tracing and redaction tests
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
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

Uvicorn's own startup/access lines stay plain text; NetPulse events are one JSON object per line. Add `--no-access-log` to see only the JSON events.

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

## Structured logging and request tracing

### Sample events for one PATCH (`X-Request-ID: lab-trace-401`)

```json
{"device_id": "RTR-401", "previous_status": "online", "new_status": "offline", "event": "device_status_changed", "request_id": "lab-trace-401", "level": "info", "logger": "netpulse.service", "timestamp": "2026-12-04T10:15:02.114Z"}
{"device_id": "RTR-401", "event": "offline_alert_created", "request_id": "lab-trace-401", "level": "info", "logger": "netpulse.events", "timestamp": "2026-12-04T10:15:02.116Z"}
{"method": "PATCH", "path": "/devices/{device_id}/status", "status_code": 200, "duration_ms": 6.41, "event": "request_completed", "request_id": "lab-trace-401", "level": "info", "logger": "netpulse.http", "timestamp": "2026-12-04T10:15:02.120Z"}
```

Find them with: `grep lab-trace-401` on the server output.

### Events

| Event | Level | Where |
|---|---|---|
| `device_registration_requested` | INFO | route |
| `device_registered` | INFO | service |
| `device_status_changed` | INFO | service (only when status actually changes) |
| `offline_alert_created` | INFO | events |
| `device_not_found` / `device_already_exists` | WARNING | exception handlers in `main.py` (`error_type`, `device_id`) |
| `unhandled_exception` | ERROR | middleware, with stack trace, then re-raised (500) |
| `request_completed` | INFO | middleware: `method`, route template `path`, `status_code`, `duration_ms` |

### request_id vs device_id

- **request_id** identifies one HTTP request. The middleware takes a safe client `X-Request-ID` (1-64 chars of `A-Z a-z 0-9 _ -`) or generates `uuid4().hex`, binds it with `structlog.contextvars`, and returns it in the response header. Routes/services never create or pass it; `merge_contextvars` adds it to every event.
- **device_id** identifies a device across many requests. Use it to follow a device's history; use request_id to follow one operation through route → service → events.

### Levels

- **INFO**: normal business milestones and request completion.
- **WARNING**: handled, expected failures (404/409); the client got a clear response.
- **ERROR**: unexpected exceptions (bugs, DB failures); includes stack trace.

### Safe logging rules

- Never log request bodies, query strings, credentials, connection URLs or raw exception messages in fields.
- Invalid `X-Request-ID` values are replaced and never logged.
- `redact_sensitive` masks `password`, `token`, `api_key`, `authorization`, `secret` (case-insensitive) with `***`. It is a **last-resort safety net**: it only checks top-level keys, not nested structures or free text, so developers must still avoid logging whole payloads or personal data.

## Persistence

Data is stored in `./netpulse.db` (created on startup, relative to the folder you run Uvicorn from). It survives restarts and is git-ignored. Tests use a fresh temporary SQLite file each and never touch `netpulse.db`.

## Runtime note: ASGI, Uvicorn and FastAPI

- **Uvicorn** is the ASGI *server*: it accepts HTTP connections and runs the event loop.
- **FastAPI** is the ASGI *application*: Uvicorn calls it for each request.
- **ASGI** lets endpoints be `async`, so the simulated probe can `await asyncio.sleep()` while the loop serves other requests.
- SQLAlchemy here is **synchronous**. Blocking calls must not run on the event loop, so DB routes are plain `def` (FastAPI runs them in a thread pool). The async probe route does its device lookup in a sync dependency for the same reason.
- The older **WSGI** interface (Flask, classic Django) is synchronous: one request occupies a worker until it returns, with no native `await`.
