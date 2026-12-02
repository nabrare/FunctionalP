"""Lab 1: seed loading, pure statistics and control decisions.

Lab 2's three small closure predicates are also used in this pipeline.
"""

import calendar
import json
import re
from datetime import datetime
from functools import reduce
from math import isfinite
from pathlib import Path
from typing import Mapping

from .domain import (
    Actuator,
    Alert,
    Command,
    Device,
    Mode,
    PlantProfile,
    Reading,
    Rule,
    Sensor,
    Zone,
    freeze_payload,
)
from .ftypes import Either, Maybe


def load_seed(path: str) -> tuple:
    """File I/O is kept here; the calculations below do not read files."""
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    zones = tuple(Zone(**item) for item in raw["zones"])
    profiles = tuple(
        PlantProfile(
            item["id"],
            item["name"],
            tuple(item["temp_range"]),
            tuple(item["hum_air_range"]),
            tuple(item["hum_soil_range"]),
            tuple(item["co2_range"]),
            item["light_min"],
        )
        for item in raw["profiles"]
    )
    devices = tuple(Device(**item) for item in raw["devices"])
    device_zones = {device.id: device.zone_id for device in devices}
    sensors = tuple(
        Sensor(**item, zone_id=device_zones[item["device_id"]])
        for item in raw["sensors"]
    )
    actuators = tuple(
        Actuator(**item, zone_id=device_zones[item["device_id"]])
        for item in raw["actuators"]
    )
    sensor_index = {sensor.id: sensor for sensor in sensors}
    readings = tuple(
        Reading(
            **item,
            zone_id=sensor_index[item["sensor_id"]].zone_id,
            kind=sensor_index[item["sensor_id"]].kind,
        )
        for item in raw["readings"]
    )
    modes = tuple(
        Mode(
            item["id"],
            item["zone_id"],
            item["profile_id"],
            tuple(tuple(period) for period in item["schedule"]),
        )
        for item in raw["modes"]
    )
    rules = tuple(Rule(**item) for item in raw["rules"])
    return zones, profiles, devices, sensors, actuators, readings, modes, rules


def readings_stats(readings: tuple[Reading, ...], kind: str) -> dict:
    """filter the parameter, map to values, reduce to a total."""
    selected = tuple(filter(lambda reading: reading.kind == kind, readings))
    values = tuple(map(lambda reading: reading.value, selected))
    if not values:
        return {"min": None, "max": None, "avg": None, "count": 0}
    total = reduce(
        lambda running_total, value: running_total + value, values, 0.0
    )
    return {
        "min": min(values),
        "max": max(values),
        "avg": total / len(values),
        "count": len(values),
    }


def in_schedule(time: str, schedule: tuple[tuple[str, str], ...]) -> bool:
    """Start is included; end is excluded. Overnight windows are supported."""
    for start, end in schedule:
        if start < end and start <= time < end:
            return True
        if start > end and (time >= start or time < end):
            return True
    return False


def next_command(
    profile: PlantProfile, rules: tuple[Rule, ...], snapshot: dict
) -> tuple[Command, ...]:
    """Return commands without operating devices or changing input."""
    ranges = {
        "temp": profile.temp_range,
        "hum_air": profile.hum_air_range,
        "hum_soil": profile.hum_soil_range,
        "co2": profile.co2_range,
        "light": (profile.light_min, float("inf")),
    }
    commands = ()
    used_actuators = frozenset()
    for rule in rules:
        if rule.kind != "range":
            continue
        settings = rule.payload
        if settings["profile_id"] != profile.id:
            continue
        if (
            "zone_id" in snapshot
            and settings["zone_id"] != snapshot["zone_id"]
        ):
            continue
        metric = settings["metric"]
        low, high = ranges[metric]
        value = snapshot[metric]
        if settings["side"] == "low":
            outside = value < low
        else:
            outside = value > high
        actuator_id = settings["actuator_id"]
        if outside and actuator_id not in used_actuators:
            command = Command(
                f"CMD-{rule.id}",
                actuator_id,
                snapshot.get("ts", snapshot["time"]),
                "ON",
                {"metric": metric, "reason": settings["side"], "value": value},
            )
            commands = commands + (command,)
            used_actuators = used_actuators | frozenset((actuator_id,))
    return commands


def by_zone(zone_id: str):
    """The returned predicate remembers the requested zone."""
    return lambda item: item.zone_id == zone_id


def by_sensor_kind(kind: str):
    return lambda item: item.kind == kind


def by_time_range(start: str, end: str):
    """Capture two dates; both limits are included."""
    start_time = datetime.fromisoformat(start)
    end_time = datetime.fromisoformat(end)
    if start_time.tzinfo is not None or end_time.tzinfo is not None:
        raise ValueError("Use local timestamps without a timezone")
    if start_time > end_time:
        raise ValueError("Start must not be after end")
    return (
        lambda reading: start_time
        <= datetime.fromisoformat(reading.ts)
        <= end_time
    )


# Lab 4: normal failure paths return containers.
def safe_sensor(sensors: tuple[Sensor, ...], sid: str) -> Maybe[Sensor]:
    sensor = next((sensor for sensor in sensors if sensor.id == sid), None)
    return Maybe(sensor)


def valid_timestamp(timestamp):
    """Check the local ISO format and calendar without exception handling."""
    if not isinstance(timestamp, str):
        return False
    match = re.fullmatch(
        r"(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})(?::(\d{2}))?", timestamp
    )
    if match is None:
        return False
    year, month, day, hour, minute, second = match.groups()
    year, month, day = int(year), int(month), int(day)
    if not 1 <= year <= 9999 or not 1 <= month <= 12:
        return False
    return (
        1 <= day <= calendar.monthrange(year, month)[1]
        and 0 <= int(hour) < 24
        and 0 <= int(minute) < 60
        and 0 <= int(second or 0) < 60
    )


def check_reading(reading, sensor, rules):
    if not valid_timestamp(reading.ts):
        return Either.left(
            {"code": "BAD_TIME", "message": "Use a valid local ISO timestamp"}
        )
    if (
        isinstance(reading.value, bool)
        or not isinstance(reading.value, (int, float))
        or not isfinite(reading.value)
    ):
        return Either.left(
            {
                "code": "BAD_NUMBER",
                "message": "Reading must be a finite number",
            }
        )
    if reading.zone_id != sensor.zone_id or reading.kind != sensor.kind:
        return Either.left(
            {
                "code": "WRONG_SENSOR",
                "message": "Reading metadata must match its sensor",
            }
        )
    for rule in rules:
        if rule.kind == "validation" and sensor.kind in rule.payload["kinds"]:
            low, high = rule.payload["min"], rule.payload["max"]
            if low <= reading.value <= high:
                return Either.right(reading)
            return Either.left(
                {
                    "code": "OUT_OF_BOUNDS",
                    "message": f"{sensor.kind} must be in [{low}, {high}]",
                }
            )
    return Either.left(
        {
            "code": "NO_VALIDATION_RULE",
            "message": "No validation rule for this sensor type",
        }
    )


def validate_reading(
    r: Reading, sensors: tuple[Sensor, ...], rules: tuple[Rule, ...]
) -> Either[Mapping, Reading]:
    # map converts a found sensor into the validation result.
    return (
        safe_sensor(sensors, r.sensor_id)
        .map(lambda sensor: check_reading(r, sensor, rules))
        .get_or_else(
            Either.left(
                {"code": "UNKNOWN_SENSOR", "message": "Sensor was not found"}
            )
        )
    )


def update_snapshot(snapshot, reading):
    updated = dict(snapshot)
    updated[reading.kind] = reading.value
    updated["ts"] = reading.ts
    updated["sensor_id"] = reading.sensor_id
    updated["zone_id"] = reading.zone_id
    return freeze_payload(updated)


def issue_alert_if_needed(
    snapshot: Mapping, profile: PlantProfile, rules: tuple[Rule, ...]
) -> Maybe[Alert]:
    limits = {
        "temp": profile.temp_range,
        "hum_air": profile.hum_air_range,
        "hum_soil": profile.hum_soil_range,
        "co2": profile.co2_range,
        "light": (profile.light_min, float("inf")),
    }
    for rule in rules:
        if rule.kind != "range" or rule.payload["profile_id"] != profile.id:
            continue
        metrics = rule.payload.get("alert_metrics", (rule.payload["metric"],))
        for metric in metrics:
            if metric not in snapshot:
                continue
            low, high = limits[metric]
            value = snapshot[metric]
            if low <= value <= high:
                continue
            status = "low" if value < low else "high"
            alert = Alert(
                f"ALERT-{snapshot['sensor_id']}-{metric}",
                snapshot["ts"],
                snapshot["zone_id"],
                snapshot["sensor_id"],
                f"{metric.upper()}_{status.upper()}",
                "warning",
                f"{metric} is {status}",
            )
            return Maybe(alert)
    return Maybe()


def reading_pipeline(reading, sensors, rules, profile, snapshot):
    def apply_reading(valid_reading):
        updated = update_snapshot(snapshot, valid_reading)
        return Either.right(updated)

    # Left skips later steps; Right continues through the pipeline.
    return (
        validate_reading(reading, sensors, rules)
        .bind(apply_reading)
        .map(
            lambda updated: (
                updated,
                issue_alert_if_needed(updated, profile, rules),
            )
        )
    )
