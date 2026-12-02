"""Web boundary: validate requests, call lab functions, send JSON."""

from dataclasses import fields, is_dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Literal, Mapping

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from core.domain import Reading
from core.memo import benchmark_forecast
from core.recursion import collect_descendant_zones, expand_schedule
from core.transforms import (
    by_sensor_kind,
    by_time_range,
    by_zone,
    in_schedule,
    next_command,
    reading_pipeline,
    readings_stats,
    safe_sensor,
)
from greenhouse.data import read_seed
from greenhouse.demos_567 import event_demo, lazy_demo, services_demo

app = FastAPI(title="Greenhouse Labs 1-8")
WEB = Path(__file__).resolve().parent.parent / "web"
app.mount("/static", StaticFiles(directory=WEB), name="static")


def to_json(value):
    """Convert immutable records and payloads at the web boundary only."""
    if is_dataclass(value):
        return {
            field.name: to_json(getattr(value, field.name))
            for field in fields(value)
        }
    if isinstance(value, Mapping):
        return {key: to_json(item) for key, item in value.items()}
    if isinstance(value, tuple):
        return [to_json(item) for item in value]
    return value


class ControlInput(BaseModel):
    zone_id: Literal["house-a", "house-b"] = "house-a"
    temp: float = Field(default=31, ge=-20, le=60)
    hum_air: int = Field(default=60, ge=0, le=100)
    hum_soil: int = Field(default=28, ge=0, le=100)
    light: int = Field(default=3000, ge=0)
    co2: int = Field(default=600, ge=0)
    time: str = "12:00"
    manual: bool = False


class FilterInput(BaseModel):
    zone_id: str = "house-a"
    kind: Literal["temp", "hum_air", "hum_soil", "light", "co2"] = "hum_soil"
    start: str = "2026-01-01T06:00"
    end: str = "2026-01-01T14:15"


class ForecastInput(BaseModel):
    zone_id: Literal["house-a", "house-b"] = "house-a"
    window: int = Field(default=60, ge=1, le=1440)
    irrigation: bool = True
    day: str = "2026-01-01"


@app.get("/")
def index():
    return FileResponse(WEB / "index.html")


@app.get("/api/data")
def data():
    zones, profiles, devices, sensors, actuators, readings, modes, rules = (
        read_seed()
    )
    return to_json(
        {
            "counts": {
                "zones": len(zones),
                "beds": sum(z.parent_id is not None for z in zones),
                "sensors": len(sensors),
                "actuators": len(actuators),
                "readings": len(readings),
                "profiles": len(profiles),
                "rules": len(rules),
            },
            "stats": {
                kind: readings_stats(readings, kind)
                for kind in ("temp", "hum_air", "hum_soil", "light", "co2")
            },
            "zones": zones,
            "profiles": profiles,
            "sensors": sensors,
            "modes": modes,
            "rules": rules,
            "sample": readings[:10],
        }
    )


@app.post("/api/demo")
def demo(body: ControlInput):
    zones, profiles, devices, sensors, actuators, readings, modes, rules = (
        read_seed()
    )
    mode = next(mode for mode in modes if mode.zone_id == body.zone_id)
    profile = next(
        profile for profile in profiles if profile.id == mode.profile_id
    )
    try:
        parsed_time = datetime.strptime(body.time, "%H:%M")
        if parsed_time.strftime("%H:%M") != body.time:
            raise ValueError("Use zero-padded time")
    except ValueError as error:
        raise HTTPException(422, "Time must be HH:MM") from error
    snapshot = body.model_dump()
    snapshot["ts"] = "2026-01-01T" + body.time
    recommended = next_command(profile, rules, snapshot)
    operating = in_schedule(body.time, mode.schedule)
    commands = recommended if operating and not body.manual else ()
    return to_json(
        {
            "profile": profile,
            "snapshot": snapshot,
            "recommendations": recommended,
            "commands": commands,
            "operating": operating,
            "schedule": mode.schedule,
        }
    )


@app.post("/api/filter")
def filter_readings(body: FilterInput):
    zones, profiles, devices, sensors, actuators, readings, modes, rules = (
        read_seed()
    )
    if body.zone_id not in tuple(zone.id for zone in zones):
        raise HTTPException(422, "Unknown zone")
    try:
        datetime.fromisoformat(body.start)
        datetime.fromisoformat(body.end)
        period = by_time_range(body.start, body.end)
    except ValueError as error:
        raise HTTPException(422, "Use ordered ISO timestamps") from error
    descendants = collect_descendant_zones(zones, body.zone_id)
    eligible = (body.zone_id,) + descendants
    selected = tuple(
        reading
        for reading in readings
        if any(by_zone(zone_id)(reading) for zone_id in eligible)
    )
    selected = tuple(filter(by_sensor_kind(body.kind), selected))
    selected = tuple(filter(period, selected))
    root = next(zone for zone in zones if zone.id == body.zone_id)
    mode = next(
        mode for mode in modes if mode.zone_id == (root.parent_id or root.id)
    )
    slots = expand_schedule(mode.schedule, body.start[:10])
    return to_json(
        {
            "count": len(selected),
            "stats": readings_stats(selected, body.kind),
            "descendants": descendants,
            "sample": selected[:10],
            "schedule": mode.schedule,
            "slot_count": len(slots),
            "first_slots": slots[:5],
            "last_slot": slots[-1],
        }
    )


@app.post("/api/forecast")
def forecast(body: ForecastInput):
    try:
        date.fromisoformat(body.day)
    except ValueError as error:
        raise HTTPException(422, "Date must be YYYY-MM-DD") from error
    profile_id = "tomato" if body.zone_id == "house-a" else "lettuce"
    return benchmark_forecast(
        body.zone_id, body.window, body.irrigation, body.day, profile_id
    )


class ReadingInput(BaseModel):
    sensor_id: str = "a1-hum_soil"
    ts: str = "2026-01-01T12:00"
    # Range validation belongs to Lab 4, so 101 reaches Either.left.
    value: float = 28


@app.post("/api/reading")
def accept_reading(body: ReadingInput):
    zones, profiles, devices, sensors, actuators, readings, modes, rules = (
        read_seed()
    )
    sensor = safe_sensor(sensors, body.sensor_id).get_or_else(None)
    zone_id = sensor.zone_id if sensor is not None else ""
    kind = sensor.kind if sensor is not None else ""
    reading = Reading(
        "LIVE", body.sensor_id, body.ts, body.value, zone_id, kind
    )
    profile_id = "tomato" if zone_id.startswith("a") else "lettuce"
    profile = next(profile for profile in profiles if profile.id == profile_id)
    snapshot = {
        "temp": 24,
        "hum_air": 60,
        "hum_soil": 55,
        "light": 6000,
        "co2": 600,
    }
    result = reading_pipeline(reading, sensors, rules, profile, snapshot)

    def accepted(pair):
        updated, alert = pair
        return {
            "status": "accepted",
            "snapshot": updated,
            "alert": alert.value,
            "stages": (
                "Reading accepted",
                "New snapshot created",
                "Alert checked",
            ),
        }

    response = result.map(accepted).get_or_else(
        {
            "status": "rejected",
            "error": result.error,
            "snapshot": snapshot,
            "stages": (
                "Reading rejected",
                "Snapshot unchanged",
                "Alert check skipped",
            ),
        }
    )
    return to_json(response)


class LazyInput(BaseModel):
    min_minutes: int = Field(default=3, ge=0, le=10)
    command_limit: int = Field(default=2, ge=1, le=10)


class EventInput(BaseModel):
    name: Literal[
        "READING",
        "MODE_TICK",
        "ACTUATE",
        "ALERT_RAISED",
        "ALERT_CLEARED",
        "DEVICE_OFFLINE",
        "DEVICE_ONLINE",
    ]
    payload: dict


class EventBatch(BaseModel):
    events: list[EventInput] = Field(default_factory=list, max_length=40)


class ServicesInput(BaseModel):
    zone_id: Literal["house-a", "house-b"] = "house-a"
    now: str = "2026-01-01T12:00"


@app.post("/api/lazy")
def lazy_control(body: LazyInput):
    return to_json(lazy_demo(body.min_minutes, body.command_limit))


@app.post("/api/events")
def events(body: EventBatch):
    try:
        result = event_demo(tuple(item.model_dump() for item in body.events))
    except (KeyError, ValueError, TypeError) as error:
        raise HTTPException(422, f"Invalid event payload: {error}") from error
    return to_json(result)


@app.post("/api/services")
def services(body: ServicesInput):
    from core.transforms import valid_timestamp

    if not valid_timestamp(body.now):
        raise HTTPException(422, "Use a valid local ISO timestamp")
    return to_json(services_demo(body.zone_id, body.now))


class WeeklyInput(BaseModel):
    start: str = "2026-01-01"


@app.post("/api/weekly")
async def weekly(body: WeeklyInput):
    from core.report import weekly_report

    try:
        start = date.fromisoformat(body.start)
        if start.isoformat() != body.start:
            raise ValueError("Use YYYY-MM-DD")
        days = [(start + timedelta(days=i)).isoformat() for i in range(7)]
    except (ValueError, OverflowError) as error:
        raise HTTPException(422, "Use a valid week start date") from error
    return to_json(await weekly_report(days))
