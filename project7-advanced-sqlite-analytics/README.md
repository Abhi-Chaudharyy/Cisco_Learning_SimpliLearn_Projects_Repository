# Project 7: Advanced SQLite Analytics

This checkpoint continues Project 6's FastAPI, SQLite and React application. Run backend commands from this directory: SQLite resolves `netpulse.db` relative to the working directory. The local lab uses a SQLite backup of Project 6's inventory; neither the submitted source nor the ZIP contains learner data.

## Run

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q
python -m uvicorn app.main:app --port 8000
```

In a second terminal, run `cd frontend && npm ci && npm run build && npm run dev`. Open <http://localhost:5173/> for React or <http://127.0.0.1:8000/docs> for Swagger. Without the Swagger CDN, use `curl http://127.0.0.1:8000/analytics/devices`. On a fresh checkout the API can start empty; register devices in React before seeding alerts. Do not copy a running SQLite file or overwrite an existing DB to reproduce screenshot counts.

## Query walkthrough

The tables are `devices(device_id PK, name, device_type, ip_address, status)` and `alerts(id PK, device_id FK, message, timestamp)`. The analytics endpoint is read-only. Offline status and alert history are separate facts.

| Response field | How it is computed | Result in this run |
| --- | --- | --- |
| `total_devices`, `online`, `offline`, `by_type` | `COUNT(*) GROUP BY device_type, status`; absent groups have zero counts. The bars share a scale across types. | 18 devices, 14 online, 4 offline. Router 6/2, switch 4/1, server 4/1. |
| `total_alerts` | Count actual alert rows, not offline devices. | 4 |
| `alerts_per_device` | `LEFT OUTER JOIN` on the device key; `COUNT(alerts.id)` ignores the unmatched null row. | All 18 devices included, 15 with zero alerts. |
| `repeated_devices` | `GROUP BY` device ID and name; `HAVING COUNT(alerts.id) > 1`; highest counts first. | Branch Router (`RTR-101`), 2 alerts. |
| `latest_alerts` | `INNER JOIN` supplies the name. A correlated `NOT EXISTS` excludes alerts with a newer timestamp **or** the same timestamp **and** a higher ID for that device. `ORDER BY` timestamp and ID descending. | Latest IDs 4, 3, 2 for the three affected devices. |

`EXPLAIN QUERY PLAN` showed a covering lookup using `ix_alerts_device_id` for the outer join, the same index for the correlated newer-alert lookup, the device primary-key index for name lookup, and a temporary B-tree for ordering. No schema change or new index was needed for this lab.

## Seed and cleanup

```bash
python -m scripts.demo_alerts
python -m scripts.demo_alerts       # same IDs, no new rows
python -m scripts.demo_alerts --cleanup
```

Each invocation backs up the existing database to a unique sibling `netpulse.before-demo-*.db` and prints its path. `--db PATH` selects another existing database. Cleanup matches only the four exact reserved Hands-on 7 demo messages, not all alerts with a `DEMO` prefix. Prefer cleanup to restoring an entire backup: restoration could discard newer learner work. No device status changes are simulated. Refresh the dashboard after an external seed or cleanup; successful UI registration already triggers refresh.

Local verification: first backup `netpulse.before-demo-20261207T055322149476Z.db`; both seed runs returned `[1, 2, 3, 4]`. SQLite `integrity_check` returned `ok`, `foreign_key_check` returned no rows, and all device columns matched Project 6. The original Project 6 DB retained zero alerts.

## Submission

Local evidence is in `evidence/`, separate from source. `analytics.json` is the complete example response; `dashboard.png`, `swagger.png`, `pytest.png` and `pytest.txt` capture the checked result. The full suite passed 54 tests with the inherited Starlette/httpx warning. The separate production build passed TypeScript and Vite (1,577 modules). Browser checks covered the empty-alert state, offline filtering, clearing filters, live refresh after seeding, and a 375-pixel viewport.

The local Git tag is `netpulse-hands-on-07`. To regenerate the source-only ZIP from the repository root:

```bash
git archive --format=zip --prefix=NetPulse_HandsOn07/ --output=project7-advanced-sqlite-analytics/NetPulse_HandsOn07_Source.zip netpulse-hands-on-07:project7-advanced-sqlite-analytics
```
