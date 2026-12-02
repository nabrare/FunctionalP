"""I/O and view boundaries for Labs 5-7; the core remains reusable."""

from datetime import datetime, timedelta
from functools import partial
from itertools import islice

from core.domain import Reading, Rule
from core.frp import create_bus
from core.lazy import iter_readings, lazy_hysteresis_control
from core.recursion import collect_descendant_zones
from core.report import (
    aggregate_day,
    calculate_control,
    clear_resolved_alerts,
    decide_control,
    format_daily_report,
    raise_snapshot_alerts,
    select_control,
    select_day,
)
from core.service import AlertService, ControlService, ReportService

from .data import read_seed


def lazy_demo(min_minutes=3, command_limit=2):
    seed = read_seed()
    profile = seed[1][0]
    values = (38, 41, 46, 46, 39, 39, 39, 47, 47, 47)
    start = datetime(2026, 1, 1, 12)
    readings = tuple(
        Reading(
            f"L{i}",
            "a1-hum_soil",
            (start + timedelta(minutes=i)).isoformat(timespec="minutes"),
            value,
            "a1",
            "hum_soil",
        )
        for i, value in enumerate(values)
    )
    rule = Rule(
        "watering",
        "hysteresis",
        {
            "profile_id": profile.id,
            "sensor_id": "a1-hum_soil",
            "actuator_id": "a-pump",
            "side": "low",
            "on": 40,
            "off": 45,
            "min_minutes": min_minutes,
        },
    )
    progress = {"consumed": 0}

    def observed_stream():
        # This counter belongs to the demonstration, not a pure core handler.
        for reading in iter_readings(readings, lambda r: r.kind == "hum_soil"):
            progress["consumed"] += 1
            yield reading

    controller = lazy_hysteresis_control(observed_stream(), profile, (rule,))
    before = progress["consumed"]
    commands = tuple(islice(controller, command_limit))
    return {
        "total_readings": len(readings),
        "consumed_before_next": before,
        "consumed_readings": progress["consumed"],
        "commands": commands,
        "command_count": len(commands),
        "thresholds": rule.payload,
        "sample_values": values,
    }


def event_demo(events=()):
    # Rebuild a request-local bus: browser sessions do not share mutable state.
    bus = create_bus()
    for item in events:
        bus.publish(item["name"], item["payload"])
    return {
        "state": bus.state,
        "events": bus.events,
        "event_count": len(bus.events),
    }


def build_services(seed, zone_id):
    mode = next(mode for mode in seed[6] if mode.zone_id == zone_id)
    profile = next(
        profile for profile in seed[1] if profile.id == mode.profile_id
    )
    selector = partial(select_control, seed=seed)
    control = ControlService(selector, calculate_control, decide_control)
    alerts = AlertService(
        seed[7],
        partial(raise_snapshot_alerts, profile=profile),
        clear_resolved_alerts,
    )
    return control, alerts, selector


def replay_day(seed, zone_id, day, control, alerts, selector):
    eligible = (zone_id,) + collect_descendant_zones(seed[0], zone_id)
    times = sorted(
        {r.ts for r in seed[5] if r.zone_id in eligible and r.ts[:10] == day}
    )
    trace = ()
    active = ()
    for now in times:
        context = selector({"zone_id": zone_id, "now": now})
        previous_ids = frozenset(alert.id for alert in active)
        snapshot = {**context["snapshot"], "active_alerts": active}
        active = alerts.evaluate_alerts(snapshot)
        raised = tuple(
            alert for alert in active if alert.id not in previous_ids
        )
        trace = trace + (
            {
                "ts": now,
                "commands": control.control_tick(zone_id, now),
                "raised": raised,
            },
        )
    return trace


def services_demo(zone_id="house-a", now="2026-01-01T12:00"):
    seed = read_seed()
    control, alerts, selector = build_services(seed, zone_id)
    selected = selector({"zone_id": zone_id, "now": now})
    calculated = calculate_control(selected)
    commands = control.control_tick(zone_id, now)
    current_alerts = alerts.evaluate_alerts(selected["snapshot"])
    day = now[:10]
    trace = replay_day(seed, zone_id, day, control, alerts, selector)
    eligible = (zone_id,) + collect_descendant_zones(seed[0], zone_id)
    profiles_by_zone = {key: selected["profile"] for key in eligible}
    report = ReportService(
        (
            partial(
                select_day, readings=seed[5], trace=trace, zone_ids=eligible
            ),
            partial(aggregate_day, profiles_by_zone=profiles_by_zone),
            format_daily_report,
        )
    )
    return {
        "snapshot": selected["snapshot"],
        "missing_metrics": selected["missing_metrics"],
        "recommendations": calculated["recommendations"],
        "operating": calculated["operating"],
        "commands": commands,
        "active_alerts": current_alerts,
        "daily_report": report.daily_report(day),
        "replay_tick_count": len(trace),
        "flow": (
            "Select latest readings",
            "Calculate recommendations",
            "Decide commands",
            "Aggregate daily replay",
        ),
    }
