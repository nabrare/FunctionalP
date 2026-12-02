from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_lazy_endpoint_exposes_actual_partial_consumption():
    result = client.post("/api/lazy", json={}).json()
    assert result["consumed_before_next"] == 0
    assert result["command_count"] == 2 and result["consumed_readings"] == 4
    full = client.post("/api/lazy", json={"command_limit": 4}).json()
    assert full["command_count"] == 4 and full["consumed_readings"] == 10


def test_event_endpoint_state_transitions_and_reset():
    event = {
        "name": "READING",
        "payload": {
            "ts": "2026-01-01T12:00",
            "zone_id": "a1",
            "kind": "temp",
            "value": 31,
        },
    }
    result = client.post("/api/events", json={"events": [event]}).json()
    assert result["state"]["zones"]["a1"]["temp"] == 31
    assert result["event_count"] == 1
    assert (
        client.post("/api/events", json={"events": []}).json()["event_count"]
        == 0
    )


def test_service_endpoint_has_intermediate_steps_and_daily_report():
    response = client.post("/api/services", json={})
    assert response.status_code == 200
    result = response.json()
    assert len(result["commands"]) == 1
    assert result["daily_report"]["reading_count"] == 1000
    assert len(result["flow"]) == 4


def test_invalid_new_requests_are_rejected():
    cases = (
        ("/api/lazy", {"command_limit": 0}),
        ("/api/lazy", {"min_minutes": -1}),
        ("/api/events", {"events": [{"name": "UNKNOWN", "payload": {}}]}),
        (
            "/api/events",
            {"events": [{"name": "READING", "payload": {"ts": "bad"}}]},
        ),
        ("/api/services", {"now": "bad"}),
    )
    for route, body in cases:
        assert client.post(route, json=body).status_code == 422
