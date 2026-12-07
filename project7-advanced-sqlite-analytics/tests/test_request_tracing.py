import json
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.db.database import get_session, unit_of_work
from app.main import app

DEVICE = {
    "device_id": "RTR-201",
    "name": "Branch Router",
    "device_type": "router",
    "ip_address": "192.168.10.21",
    "status": "online",
}


@pytest.fixture
def client(session_factory) -> Iterator[TestClient]:
    def override_get_session():
        yield from unit_of_work(session_factory)

    app.dependency_overrides[get_session] = override_get_session
    try:
        # No `with` block: lifespan (create_tables on netpulse.db) is intentionally not run.
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()


def read_events(capsys) -> list[dict]:
    out = capsys.readouterr().out
    return [json.loads(line) for line in out.splitlines() if line.startswith("{")]


def events_named(events: list[dict], name: str) -> list[dict]:
    return [e for e in events if e["event"] == name]


def test_generated_request_id_is_returned(client):
    response = client.get("/health")

    request_id = response.headers["X-Request-ID"]
    assert response.status_code == 200
    assert len(request_id) == 32 and all(c in "0123456789abcdef" for c in request_id)


def test_list_filtering_pagination_and_request_id(client):
    for device_id, name, device_type, status in [
        ("C", "Cisco Switch", "switch", "offline"),
        ("A", "Cisco Router", "router", "online"),
        ("B", "Branch Router", "router", "offline"),
    ]:
        assert client.post("/devices", json={**DEVICE, "device_id": device_id, "name": name,
                                          "device_type": device_type, "status": status}).status_code == 201
    response = client.get("/devices", headers={"X-Request-ID": "list-check"})
    assert response.headers["X-Request-ID"] == "list-check"
    assert [device["device_id"] for device in response.json()] == ["A", "B", "C"]
    assert [device["device_id"] for device in client.get("/devices?status=offline&device_type=router").json()] == ["B"]
    assert [device["device_id"] for device in client.get("/devices?search=cIsCo").json()] == ["A", "C"]
    assert [device["device_id"] for device in client.get("/devices?limit=1&offset=1").json()] == ["B"]
    assert [device["device_id"] for device in client.get("/devices?offset=1").json()] == ["B", "C"]


@pytest.mark.parametrize("query", ["limit=0", "limit=101", "offset=-1"])
def test_list_invalid_pagination(client, query):
    assert client.get(f"/devices?{query}").status_code == 422


@pytest.mark.parametrize("field,value", [
    ("device_id", ""),
    ("name", ""),
    ("device_type", "invalid"),
    ("ip_address", "999.1.1.1"),
])
def test_registration_rejects_invalid_fields(client, field, value):
    response = client.post("/devices", json={**DEVICE, field: value})
    assert response.status_code == 422
    assert response.json()["detail"]


def test_registration_persists_and_duplicate_id_is_rejected(client):
    payload = {key: value for key, value in DEVICE.items() if key != "status"}
    created = client.post("/devices", json=payload, headers={"X-Request-ID": "register-check"})
    assert created.status_code == 201
    assert created.headers["X-Request-ID"] == "register-check"
    assert created.json()["status"] == "online"
    assert client.get(f"/devices/{DEVICE['device_id']}").json() == created.json()
    duplicate = client.post("/devices", json=payload)
    assert duplicate.status_code == 409
    assert DEVICE["device_id"] in duplicate.json()["detail"]


def test_combined_search_and_filters_and_empty_results(client):
    client.post("/devices", json={**DEVICE, "name": "Chennai Router"})
    client.post("/devices", json={**DEVICE, "device_id": "SW-1", "name": "Chennai Switch",
                                 "device_type": "switch", "status": "offline"})
    response = client.get("/devices?search=chennai&status=online&device_type=router")
    assert response.status_code == 200
    assert [device["device_id"] for device in response.json()] == [DEVICE["device_id"]]
    assert client.get("/devices?search=NoSuchDevice").json() == []


def test_supplied_request_id_is_echoed_and_logged(client, capsys):
    capsys.readouterr()
    response = client.get("/health", headers={"X-Request-ID": "lab-trace-101"})

    assert response.headers["X-Request-ID"] == "lab-trace-101"
    completed = events_named(read_events(capsys), "request_completed")
    assert len(completed) == 1
    event = completed[0]
    assert event["request_id"] == "lab-trace-101"
    assert event["level"] == "info"
    assert "timestamp" in event
    assert event["method"] == "GET"
    assert event["path"] == "/health"
    assert event["status_code"] == 200
    assert isinstance(event["duration_ms"], float)


@pytest.mark.parametrize("bad_id", ["has spaces", "x" * 65, "semi;colon", "<script>"])
def test_invalid_request_id_is_replaced_and_never_logged(client, capsys, bad_id):
    capsys.readouterr()
    response = client.get("/health", headers={"X-Request-ID": bad_id})

    returned = response.headers["X-Request-ID"]
    assert returned != bad_id
    assert len(returned) == 32
    assert bad_id not in capsys.readouterr().out


def test_not_found_logs_one_warning_and_completion(client, capsys):
    capsys.readouterr()
    response = client.get("/devices/unknown-404", headers={"X-Request-ID": "lab-trace-301"})

    assert response.status_code == 404
    assert response.json() == {"detail": "Device 'unknown-404' not found"}
    events = [e for e in read_events(capsys) if e.get("request_id") == "lab-trace-301"]
    warnings = [e for e in events if e["level"] == "warning"]
    assert len(warnings) == 1
    assert warnings[0]["event"] == "device_not_found"
    assert warnings[0]["error_type"] == "DeviceNotFoundError"
    assert warnings[0]["device_id"] == "unknown-404"
    completed = events_named(events, "request_completed")
    assert len(completed) == 1
    assert completed[0]["status_code"] == 404
    assert completed[0]["path"] == "/devices/{device_id}"


def test_duplicate_device_still_409_with_warning(client, capsys):
    client.post("/devices", json=DEVICE)
    capsys.readouterr()

    response = client.post("/devices", json=DEVICE)

    assert response.status_code == 409
    warnings = [e for e in read_events(capsys) if e["level"] == "warning"]
    assert [w["event"] for w in warnings] == ["device_already_exists"]


def test_invalid_payload_still_422(client):
    response = client.patch("/devices/RTR-201/status", json={"status": "bogus"})

    assert response.status_code == 422


def test_request_body_is_not_logged(client, capsys):
    capsys.readouterr()
    client.post("/devices", json={**DEVICE, "name": "Body-Marker-XYZ"})

    assert "Body-Marker-XYZ" not in capsys.readouterr().out


def test_offline_workflow_is_traceable_and_creates_one_alert(client, capsys):
    assert client.post("/devices", json=DEVICE).status_code == 201
    capsys.readouterr()

    response = client.patch(
        "/devices/RTR-201/status", json={"status": "offline"}, headers={"X-Request-ID": "lab-trace-201"}
    )

    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == "lab-trace-201"
    events = read_events(capsys)
    traced = {e["event"] for e in events if e.get("request_id") == "lab-trace-201"}
    assert {"device_status_changed", "offline_alert_created", "request_completed"} <= traced
    assert len(client.get("/alerts").json()) == 1

    capsys.readouterr()
    client.patch("/devices/RTR-201/status", json={"status": "offline"}, headers={"X-Request-ID": "lab-trace-202"})

    assert events_named(read_events(capsys), "offline_alert_created") == []
    assert len(client.get("/alerts").json()) == 1


def test_registration_events_share_request_id(client, capsys):
    capsys.readouterr()
    client.post("/devices", json=DEVICE, headers={"X-Request-ID": "lab-trace-reg"})

    events = [e for e in read_events(capsys) if e.get("request_id") == "lab-trace-reg"]
    names = [e["event"] for e in events]
    assert names == ["device_registration_requested", "device_registered", "request_completed"]
    assert all(e["device_id"] == "RTR-201" for e in events[:2])
