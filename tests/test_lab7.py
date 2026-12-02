from functools import partial

from core.compose import compose, pipe
from core.domain import Command, Reading
from core.report import (
    aggregate_day,
    calculate_control,
    clear_resolved_alerts,
    format_daily_report,
    raise_snapshot_alerts,
    select_control,
    select_day,
)
from core.service import AlertService, ControlService, ReportService
from greenhouse.data import read_seed
from greenhouse.demos_567 import services_demo


def test_compose_and_pipe_have_documented_order_and_identity():
    def add(value):
        return value + 1

    def double(value):
        return value * 2

    assert pipe(3, add, double) == compose(double, add)(3) == 8
    marker = object()
    assert pipe(marker) is marker and compose()(marker) is marker


def test_control_service_accepts_injected_calculations():
    calls = []

    def select(context):
        calls.append("select")
        return {**context, "value": 3}

    def calculate(context):
        calls.append("calculate")
        return {**context, "value": context["value"] * 2}

    def decide(context):
        calls.append("decide")
        return (context["zone_id"], context["value"])

    service = ControlService(select, calculate, decide)
    assert service.control_tick("custom-zone", "custom-time") == (
        "custom-zone",
        6,
    )
    assert calls == ["select", "calculate", "decide"]


def test_alert_service_accepts_injected_stages_without_mutating_input():
    snapshot = {"value": 2}
    service = AlertService(
        ("example-rule",),
        lambda context: {
            **context,
            "raised": context["snapshot"]["value"] + len(context["rules"]),
        },
        lambda context: (context["raised"],),
    )
    assert service.evaluate_alerts(snapshot) == (3,)
    assert snapshot == {"value": 2}


def test_real_alert_stages_keep_active_timestamp_and_clear_resolved():
    seed = read_seed()
    profile = seed[1][0]
    alerts = AlertService(
        seed[7],
        partial(raise_snapshot_alerts, profile=profile),
        clear_resolved_alerts,
    )
    snapshot = {
        "hum_soil": 28,
        "ts": "2026-01-01T12:00",
        "zone_id": "house-a",
        "sources": {"hum_soil": "a1-hum_soil"},
    }
    first = alerts.evaluate_alerts(snapshot)
    assert len(first) == 1
    again = alerts.evaluate_alerts(
        {**snapshot, "ts": "2026-01-01T12:10", "active_alerts": first}
    )
    assert again[0].ts == first[0].ts
    assert (
        alerts.evaluate_alerts(
            {**snapshot, "hum_soil": 55, "active_alerts": first}
        )
        == ()
    )


def test_report_time_weights_are_not_sample_percentages():
    profile = read_seed()[1][0]
    readings = (
        Reading("2", "temp", "2026-01-01T08:10", 24, "a1", "temp"),
        Reading("1", "temp", "2026-01-01T08:00", 31, "a1", "temp"),
        Reading("3", "temp", "2026-01-01T08:40", 24, "a1", "temp"),
    )
    command = Command("C", "fan", "2026-01-01T08:00", "ON")
    trace = ({"ts": command.ts, "commands": (command,), "raised": ("alert",)},)
    service = ReportService(
        (
            partial(
                select_day, readings=readings, trace=trace, zone_ids=("a1",)
            ),
            partial(aggregate_day, profiles_by_zone={"a1": profile}),
            format_daily_report,
        )
    )
    report = service.daily_report("2026-01-01")
    assert report["covered_sensor_minutes"] == 40
    assert report["outside_sensor_minutes"] == 10
    assert report["percent_outside"] == 25
    assert report["command_count"] == report["alert_count"] == 1
    assert readings[0].id == "2"


def test_empty_day_has_no_invented_coverage_or_counts():
    seed = read_seed()
    service = ReportService(
        (
            partial(select_day, readings=seed[5], trace=(), zone_ids=("a1",)),
            partial(aggregate_day, profiles_by_zone={"a1": seed[1][0]}),
            format_daily_report,
        )
    )
    report = service.daily_report("2026-01-02")
    assert report["reading_count"] == 0 and report["percent_outside"] is None
    assert report["command_count"] == report["alert_count"] == 0


def test_control_selector_uses_no_future_readings_and_lists_defaults():
    context = select_control(
        {"zone_id": "house-a", "now": "2026-01-01T12:00"}, read_seed()
    )
    assert context["snapshot"]["hum_soil"] == 34
    assert context["missing_metrics"] == ("light",)
    calculated = calculate_control(context)
    assert tuple(c.actuator_id for c in calculated["recommendations"]) == (
        "a-pump",
    )


def test_integration_current_tick_and_historical_report():
    result = services_demo()
    assert len(result["commands"]) == 1
    assert result["replay_tick_count"] == 100
    report = result["daily_report"]
    assert report["reading_count"] == 1000
    assert report["command_count"] == 49 and report["alert_count"] == 14
    closed = services_demo(now="2026-01-01T23:00")
    assert closed["commands"] == () and not closed["operating"]
