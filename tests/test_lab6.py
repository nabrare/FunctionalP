import pytest

from core.domain import Event
from core.frp import EventBus, create_bus, initial_state, on_reading

TS = "2026-01-01T12:00"


def test_subscriber_is_pure_and_repeatable():
    state = initial_state()
    event = Event(
        "E1", TS, "READING", {"zone_id": "a1", "kind": "temp", "value": 31}
    )
    result = on_reading(event, state)
    assert state == initial_state()
    assert result == on_reading(event, state)
    assert result["zones"]["a1"]["temp"] == 31
    with pytest.raises(TypeError):
        result["zones"]["a1"]["temp"] = 99


def test_reading_events_update_new_snapshots():
    bus = create_bus()
    first = bus.publish(
        "READING", {"ts": TS, "zone_id": "a1", "kind": "temp", "value": 31}
    )
    bus.publish(
        "READING", {"ts": TS, "zone_id": "a1", "kind": "hum_soil", "value": 28}
    )
    assert "hum_soil" not in first["zones"]["a1"]
    assert bus.state["zones"]["a1"]["hum_soil"] == 28
    assert len(bus.events) == 2


def test_alert_raise_and_clear():
    bus = create_bus()
    payload = {
        "ts": TS,
        "alert_id": "hot",
        "zone_id": "a1",
        "sensor_id": "temp",
        "code": "TEMP_HIGH",
        "message": "Too hot",
    }
    bus.publish("ALERT_RAISED", payload)
    assert bus.state["alerts"]["hot"].message == "Too hot"
    bus.publish("ALERT_CLEARED", {"ts": TS, "alert_id": "hot"})
    assert not bus.state["alerts"]


def test_mode_actuation_and_device_events():
    bus = create_bus()
    bus.publish(
        "MODE_TICK",
        {
            "ts": TS,
            "zone_id": "house-a",
            "mode": "auto",
            "schedule": (("06:00", "22:00"),),
        },
    )
    bus.publish("ACTUATE", {"ts": TS, "actuator_id": "fan", "action": "ON"})
    bus.publish("DEVICE_OFFLINE", {"ts": TS, "device_id": "D1"})
    assert bus.state["devices"]["D1"] == "offline"
    bus.publish("DEVICE_ONLINE", {"ts": TS, "device_id": "D1"})
    assert bus.state["devices"]["D1"] == "online"
    assert bus.state["commands"][0].action == "ON"
    assert bus.state["modes"]["house-a"]["mode"] == "auto"


def test_multiple_subscribers_run_in_order():
    bus = EventBus({"value": 0})
    bus.subscribe("X", lambda event, state: {"value": state["value"] + 1})
    bus.subscribe("X", lambda event, state: {"value": state["value"] * 10})
    assert bus.publish("X", {"ts": TS})["value"] == 10


def test_bus_freezes_payload_and_caller_state():
    original = {"value": 0}
    bus = EventBus(original)
    bus.subscribe(
        "X", lambda event, state: {"value": event.payload["items"][0]}
    )
    payload = {"ts": TS, "items": [7]}
    bus.publish("X", payload)
    payload["items"][0] = 99
    assert bus.events[0].payload["items"] == (7,)
    assert original == {"value": 0}


def test_mutating_subscriber_is_rejected():
    bus = EventBus({"value": 0})

    def bad(event, state):
        state["value"] = 99
        return state

    bus.subscribe("X", bad)
    with pytest.raises(TypeError):
        bus.publish("X", {"ts": TS})
    assert bus.state["value"] == 0 and bus.events == ()


def test_failed_later_handler_does_not_commit_partial_state():
    bus = EventBus({"value": 0})
    bus.subscribe("X", lambda event, state: {"value": 1})

    def fail(event, state):
        raise ValueError("Expected failure")

    bus.subscribe("X", fail)
    with pytest.raises(ValueError):
        bus.publish("X", {"ts": TS})
    assert bus.state["value"] == 0 and bus.events == ()


def test_unknown_event_and_invalid_timestamp():
    bus = create_bus()
    with pytest.raises(ValueError):
        bus.publish("UNKNOWN", {"ts": TS})
    with pytest.raises(ValueError):
        bus.publish("READING", {"ts": "bad"})
    assert bus.events == ()
