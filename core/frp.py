"""Lab 6: a small event bus with pure, immutable view updates."""

from collections.abc import Mapping

from .domain import Alert, Command, Event, freeze_payload
from .transforms import valid_timestamp


def initial_state():
    return freeze_payload(
        {"zones": {}, "alerts": {}, "commands": (), "modes": {}, "devices": {}}
    )


class EventBus:
    """The bus coordinates state; subscribers perform pure transformations."""

    def __init__(self, state=None):
        self._state = freeze_payload(
            initial_state() if state is None else state
        )
        self._handlers = {}
        self._events = ()

    @property
    def state(self):
        return self._state

    @property
    def events(self):
        return self._events

    def subscribe(self, name, handler):
        if not name or not callable(handler):
            raise ValueError("Supply an event name and a callable handler")
        self._handlers[name] = self._handlers.get(name, ()) + (handler,)

    def publish(self, name, payload):
        if name not in self._handlers:
            raise ValueError("No subscriber for this event")
        if not valid_timestamp(payload.get("ts")):
            raise ValueError("An event needs a valid ts timestamp")
        event = Event(
            f"E{len(self._events) + 1}", payload["ts"], name, payload
        )
        updated = self._state
        for handler in self._handlers[name]:
            result = handler(event, updated)
            if not isinstance(result, Mapping):
                raise ValueError("A handler must return a mapping")
            updated = freeze_payload(result)
        # Commit only after every subscriber has finished successfully.
        self._state = updated
        self._events = self._events + (event,)
        return self._state


def on_reading(event, state):
    data = event.payload
    zone_id = data["zone_id"]
    previous = state["zones"].get(zone_id, {})
    current = {**previous, data["kind"]: data["value"], "ts": event.ts}
    return freeze_payload(
        {**state, "zones": {**state["zones"], zone_id: current}}
    )


def on_mode_tick(event, state):
    data = event.payload
    current = {
        "mode": data["mode"],
        "schedule": data["schedule"],
        "ts": event.ts,
    }
    return freeze_payload(
        {**state, "modes": {**state["modes"], data["zone_id"]: current}}
    )


def on_actuate(event, state):
    data = event.payload
    if data["action"] not in ("ON", "OFF"):
        raise ValueError("Demo action must be ON or OFF")
    command = Command(
        f"CMD-{event.id}",
        data["actuator_id"],
        event.ts,
        data["action"],
        {"source": event.name},
    )
    return freeze_payload(
        {**state, "commands": state["commands"] + (command,)}
    )


def on_alert_raised(event, state):
    data = event.payload
    alert = Alert(
        data["alert_id"],
        event.ts,
        data["zone_id"],
        data["sensor_id"],
        data["code"],
        "warning",
        data["message"],
    )
    return freeze_payload(
        {**state, "alerts": {**state["alerts"], alert.id: alert}}
    )


def on_alert_cleared(event, state):
    alerts = {
        key: alert
        for key, alert in state["alerts"].items()
        if key != event.payload["alert_id"]
    }
    return freeze_payload({**state, "alerts": alerts})


def on_device_status(event, state):
    status = "offline" if event.name == "DEVICE_OFFLINE" else "online"
    devices = {**state["devices"], event.payload["device_id"]: status}
    return freeze_payload({**state, "devices": devices})


def create_bus():
    bus = EventBus()
    bus.subscribe("READING", on_reading)
    bus.subscribe("MODE_TICK", on_mode_tick)
    bus.subscribe("ACTUATE", on_actuate)
    bus.subscribe("ALERT_RAISED", on_alert_raised)
    bus.subscribe("ALERT_CLEARED", on_alert_cleared)
    bus.subscribe("DEVICE_OFFLINE", on_device_status)
    bus.subscribe("DEVICE_ONLINE", on_device_status)
    return bus
