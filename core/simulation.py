"""Lab 8: replay an observed greenhouse day without changing inputs."""

from functools import partial
from pathlib import Path

from .domain import Rule
from .frp import create_bus
from .lazy import iter_readings, lazy_hysteresis_control
from .memo import forecast_key, soil_humidity_forecast
from .recursion import collect_descendant_zones
from .report import (
    aggregate_day,
    clear_resolved_alerts,
    format_daily_report,
    raise_snapshot_alerts,
    select_control,
    select_day,
)
from .service import AlertService, ReportService
from .transforms import in_schedule, load_seed


def load_simulation_seed():
    path = Path(__file__).resolve().parent.parent / "data" / "seed.json"
    return load_seed(str(path))


def simulate_zone(zone_id, day, readings, modes, seed):
    """Synchronous worker, called in a thread by the async report functions."""
    mode = next(mode for mode in modes if mode.zone_id == zone_id)
    profile = next(p for p in seed[1] if p.id == mode.profile_id)
    eligible = (zone_id,) + collect_descendant_zones(seed[0], zone_id)
    selected = tuple(
        sorted(
            (r for r in readings if r.zone_id in eligible),
            key=lambda r: (r.ts, r.id),
        )
    )
    bus = create_bus()
    soil = tuple(r for r in selected if r.kind == "hum_soil")
    # One representative soil sensor drives the greenhouse's single pump.
    # Other beds still contribute to forecasts, alerts and report coverage.
    sensor_id = soil[0].sensor_id if soil else None
    pump = next(
        (a for a in seed[4] if a.zone_id == zone_id and a.kind == "pump"),
        None,
    )
    settings = ()
    if sensor_id is not None and pump is not None:
        settings = (
            Rule(
                "weekly-pump",
                "hysteresis",
                {
                    "profile_id": profile.id,
                    "sensor_id": sensor_id,
                    "actuator_id": pump.id,
                    "side": "low",
                    "on": profile.hum_soil_range[0],
                    "off": profile.hum_soil_range[0] + 5,
                    "min_minutes": 3,
                },
            ),
        )

    def stream():
        for reading in iter_readings(selected, lambda item: True):
            bus.publish(
                "READING",
                {
                    "ts": reading.ts,
                    "zone_id": reading.zone_id,
                    "kind": reading.kind,
                    "value": reading.value,
                },
            )
            if in_schedule(reading.ts[11:16], mode.schedule):
                yield reading

    # Materialization is at the report boundary, not in the lazy controller.
    commands = tuple(lazy_hysteresis_control(stream(), profile, settings))
    for command in commands:
        bus.publish(
            "ACTUATE",
            {
                "ts": command.ts,
                "actuator_id": command.actuator_id,
                "action": command.action,
            },
        )
    forecasts = ()
    for bed in sorted({r.zone_id for r in soil}):
        bed_readings = tuple(r for r in soil if r.zone_id == bed)
        key = forecast_key(bed, day, 60, profile.id)
        first = soil_humidity_forecast(key, bed_readings)
        cached = soil_humidity_forecast(key, bed_readings)
        forecasts += (
            {
                "zone_id": bed,
                "last_forecast": cached[-1],
                "same_cached_object": first is cached,
            },
        )
    alerts = AlertService(
        seed[7],
        partial(raise_snapshot_alerts, profile=profile),
        clear_resolved_alerts,
    )
    local_seed = (*seed[:5], selected, modes, seed[7])
    active = ()
    trace = ()
    for now in sorted({r.ts for r in selected}):
        context = select_control({"zone_id": zone_id, "now": now}, local_seed)
        previous_ids = frozenset(alert.id for alert in active)
        active = alerts.evaluate_alerts(
            {**context["snapshot"], "active_alerts": active}
        )
        raised = tuple(a for a in active if a.id not in previous_ids)
        trace += (
            {
                "ts": now,
                "commands": tuple(c for c in commands if c.ts == now),
                "raised": raised,
            },
        )
    reporter = ReportService(
        (
            partial(
                select_day, readings=selected, trace=trace, zone_ids=eligible
            ),
            partial(
                aggregate_day, profiles_by_zone={z: profile for z in eligible}
            ),
            format_daily_report,
        )
    )
    report = reporter.daily_report(day)
    return {
        **report,
        "zone_id": zone_id,
        "count_source": "Lab 5 pump transitions and new alert activations",
        "controller_sensor": sensor_id,
        "commands": commands,
        "forecasts": forecasts,
        "event_count": len(bus.events),
        "final_zones": bus.state["zones"],
    }


def combine_reports(reports):
    """Weight percentages by observed sensor-time, including missing days."""
    covered = sum(r["covered_sensor_minutes"] for r in reports)
    outside = sum(r["outside_sensor_minutes"] for r in reports)
    return {
        "reading_count": sum(r["reading_count"] for r in reports),
        "command_count": sum(r["command_count"] for r in reports),
        "alert_count": sum(r["alert_count"] for r in reports),
        "covered_sensor_minutes": covered,
        "outside_sensor_minutes": outside,
        "percent_outside": (
            round(100 * outside / covered, 2) if covered else None
        ),
    }
