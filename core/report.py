"""Lab 7 pure selection, control, alert and reporting stages."""

from dataclasses import replace
from datetime import date, datetime

from .domain import Mode, Reading, freeze_payload
from .recursion import collect_descendant_zones
from .transforms import in_schedule, issue_alert_if_needed, next_command


def select_control(context, seed):
    zones, profiles, devices, sensors, actuators, readings, modes, rules = seed
    zone_id, now = context["zone_id"], context["now"]
    datetime.fromisoformat(now)
    mode = next((m for m in modes if m.zone_id == zone_id), None)
    if mode is None:
        raise ValueError("Select a greenhouse with an operating mode")
    profile = next(p for p in profiles if p.id == mode.profile_id)
    eligible = (zone_id,) + collect_descendant_zones(zones, zone_id)
    history = tuple(
        sorted(
            (
                r
                for r in readings
                if r.zone_id in eligible
                and r.ts <= now
                and r.ts[:10] == now[:10]
            ),
            key=lambda r: r.ts,
        )
    )
    # Missing parameters are neutral defaults, not historical observations.
    snapshot = {
        "temp": sum(profile.temp_range) / 2,
        "hum_air": sum(profile.hum_air_range) / 2,
        "hum_soil": sum(profile.hum_soil_range) / 2,
        "co2": sum(profile.co2_range) / 2,
        "light": profile.light_min,
    }
    sources = {}
    for reading in history:
        snapshot[reading.kind] = reading.value
        sources[reading.kind] = reading.sensor_id
    snapshot.update(
        {"zone_id": zone_id, "ts": now, "time": now[11:16], "sources": sources}
    )
    return {
        **context,
        "snapshot": freeze_payload(snapshot),
        "missing_metrics": tuple(
            k
            for k in ("temp", "hum_air", "hum_soil", "co2", "light")
            if k not in sources
        ),
        "profile": profile,
        "rules": rules,
        "mode": mode,
    }


def calculate_control(context):
    commands = next_command(
        context["profile"], context["rules"], context["snapshot"]
    )
    return {
        **context,
        "recommendations": commands,
        "operating": in_schedule(
            context["now"][11:16], context["mode"].schedule
        ),
    }


def decide_control(context):
    if not context["operating"]:
        return ()
    return tuple(
        replace(command, id=f"{command.id}-{context['now']}")
        for command in context["recommendations"]
    )


def raise_snapshot_alerts(context, profile):
    snapshot = context["snapshot"]
    candidates = ()
    for metric in ("temp", "hum_air", "hum_soil", "co2", "light"):
        if metric not in snapshot:
            continue
        single = {
            metric: snapshot[metric],
            "ts": snapshot["ts"],
            "zone_id": snapshot["zone_id"],
            "sensor_id": snapshot.get("sources", {}).get(metric),
        }
        alert = issue_alert_if_needed(single, profile, context["rules"]).value
        if alert is not None:
            stable_id = f"{snapshot['zone_id']}-{alert.code}"
            candidates = candidates + (replace(alert, id=stable_id),)
    return {**context, "candidates": candidates}


def clear_resolved_alerts(context):
    previous = {
        alert.id: alert
        for alert in context["snapshot"].get("active_alerts", ())
    }
    # Only currently raised IDs survive. Keep first-raised timestamps.
    return tuple(
        previous.get(alert.id, alert) for alert in context["candidates"]
    )


def select_day(context, readings, trace, zone_ids):
    day = context["date"]
    date.fromisoformat(day)
    return {
        **context,
        "readings": tuple(
            r for r in readings if r.zone_id in zone_ids and r.ts[:10] == day
        ),
        "trace": tuple(row for row in trace if row["ts"][:10] == day),
    }


def aggregate_day(context, profiles_by_zone):
    groups = {}
    for reading in context["readings"]:
        groups.setdefault(reading.sensor_id, []).append(reading)
    covered, outside = 0.0, 0.0
    for group in groups.values():
        ordered = sorted(group, key=lambda reading: reading.ts)
        for current, following in zip(ordered, ordered[1:]):
            minutes = (
                datetime.fromisoformat(following.ts)
                - datetime.fromisoformat(current.ts)
            ).total_seconds() / 60
            profile = profiles_by_zone[current.zone_id]
            ranges = {
                "temp": profile.temp_range,
                "hum_air": profile.hum_air_range,
                "hum_soil": profile.hum_soil_range,
                "co2": profile.co2_range,
                "light": (profile.light_min, float("inf")),
            }
            low, high = ranges[current.kind]
            covered += minutes
            if not low <= current.value <= high:
                outside += minutes
    return {
        **context,
        "covered_minutes": covered,
        "outside_minutes": outside,
        "command_count": sum(len(row["commands"]) for row in context["trace"]),
        "alert_count": sum(len(row["raised"]) for row in context["trace"]),
    }


def format_daily_report(context):
    covered = context["covered_minutes"]
    return {
        "date": context["date"],
        "reading_count": len(context["readings"]),
        "covered_sensor_minutes": covered,
        "outside_sensor_minutes": context["outside_minutes"],
        "percent_outside": (
            round(100 * context["outside_minutes"] / covered, 2)
            if covered
            else None
        ),
        "command_count": context["command_count"],
        "alert_count": context["alert_count"],
        "count_source": "Replay command requests and new alert activations",
        "coverage": "First-to-last per sensor; hold until next sample",
    }


async def simulate_day(
    readings: list[Reading], modes: list[Mode], *, seed=None
) -> dict:
    """Concurrently replay zones for a single day using real worker threads.

    Lists are accepted per the assignment; copies are made immediately.
    No caller-owned reading, mode or collection is modified.
    """
    import asyncio

    from .simulation import (
        combine_reports,
        load_simulation_seed,
        simulate_zone,
    )

    readings, modes = tuple(readings), tuple(modes)
    days = frozenset(r.ts[:10] for r in readings)
    if len(days) > 1:
        raise ValueError("simulate_day accepts readings from one day")
    if len({m.zone_id for m in modes}) != len(modes):
        raise ValueError("Use one mode per greenhouse")
    if seed is None:
        seed = await asyncio.to_thread(load_simulation_seed)
    day = next(iter(days), None)
    results = (
        await asyncio.gather(
            *(
                asyncio.to_thread(
                    simulate_zone, mode.zone_id, day, readings, modes, seed
                )
                for mode in modes
            )
        )
        if readings
        else ()
    )
    zones = tuple(results)
    return {"date": day, "zones": zones, **combine_reports(zones)}


async def weekly_report(days: list[str]) -> dict:
    """Load once, gather independent days, then combine observed coverage."""
    import asyncio

    from .simulation import combine_reports, load_simulation_seed

    days = tuple(days)
    if len(set(days)) != len(days):
        raise ValueError("Report dates must be unique")
    for day in days:
        if date.fromisoformat(day).isoformat() != day:
            raise ValueError("Use YYYY-MM-DD dates")
    seed = await asyncio.to_thread(load_simulation_seed)
    results = await asyncio.gather(
        *(
            simulate_day(
                tuple(r for r in seed[5] if r.ts[:10] == day),
                seed[6],
                seed=seed,
            )
            for day in days
        )
    )
    daily = tuple(
        {**result, "date": day} for day, result in zip(days, results)
    )
    return {
        "days": daily,
        **combine_reports(daily),
        "days_with_data": sum(day["reading_count"] > 0 for day in daily),
        "data_source": "Classroom seed observations; missing days stay empty",
        "execution": "asyncio.gather with asyncio.to_thread zone workers",
        "flow": (
            "Load seed",
            "READING events and lazy stream",
            "Hysteresis pump transitions",
            "Cached soil forecasts",
            "Rules and alerts",
            "Weighted weekly report",
        ),
    }
