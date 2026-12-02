"""Lab 5: process readings on demand and avoid rapid actuator switching."""

from collections.abc import Callable, Iterable, Iterator
from datetime import datetime
from math import isfinite

from .domain import Command, PlantProfile, Reading, Rule


def iter_readings(
    readings: tuple[Reading, ...], pred: Callable[[Reading], bool]
) -> Iterator[Reading]:
    """No intermediate list: inspect the next item only when requested."""
    for reading in readings:
        if pred(reading):
            yield reading


def lazy_hysteresis_control(
    stream: Iterable[Reading],
    profile: PlantProfile,
    rules: tuple[Rule, ...],
) -> Iterator[Command]:
    """Emit only state changes, keeping local state for each actuator.

    A low-side rule switches ON at/below on, OFF at/above off.
    A high-side rule reverses those comparisons. The minimum interval
    applies to both ON and OFF. Each actuator starts OFF.
    """
    settings = tuple(
        rule.payload
        for rule in rules
        if rule.kind == "hysteresis"
        and rule.payload["profile_id"] == profile.id
    )
    actuator_ids = tuple(item["actuator_id"] for item in settings)
    if len(set(actuator_ids)) != len(actuator_ids):
        raise ValueError("Use one hysteresis rule per actuator")
    for item in settings:
        if item["side"] not in ("low", "high"):
            raise ValueError("Side must be low or high")
        valid_gap = (
            item["on"] < item["off"]
            if item["side"] == "low"
            else item["on"] > item["off"]
        )
        if not valid_gap or item["min_minutes"] < 0:
            raise ValueError("Invalid thresholds or minimum interval")
    active = {}
    last_change = {}
    previous_time = None
    for reading in stream:
        now = datetime.fromisoformat(reading.ts)
        if previous_time is not None and now < previous_time:
            raise ValueError("Readings must be in chronological order")
        previous_time = now
        if not isfinite(reading.value):
            raise ValueError("Reading must be finite")
        for item in settings:
            if reading.sensor_id != item["sensor_id"]:
                continue
            actuator_id = item["actuator_id"]
            was_on = active.get(actuator_id, False)
            wants_on = was_on
            if item["side"] == "low":
                if reading.value <= item["on"]:
                    wants_on = True
                elif reading.value >= item["off"]:
                    wants_on = False
            else:
                if reading.value >= item["on"]:
                    wants_on = True
                elif reading.value <= item["off"]:
                    wants_on = False
            if wants_on == was_on:
                continue
            last = last_change.get(actuator_id)
            if last is not None:
                elapsed = (now - last).total_seconds() / 60
                if elapsed < item["min_minutes"]:
                    continue
            active[actuator_id] = wants_on
            last_change[actuator_id] = now
            action = "ON" if wants_on else "OFF"
            yield Command(
                f"LAZY-{actuator_id}-{reading.id}",
                actuator_id,
                reading.ts,
                action,
                {"metric": reading.kind, "value": reading.value},
            )
