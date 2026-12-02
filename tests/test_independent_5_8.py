"""Independent-work block: five additional behavior checks per Lab 5-8."""

import asyncio
from dataclasses import replace

import pytest

from core.compose import compose, pipe
from core.domain import Event, Reading, Rule
from core.frp import create_bus, initial_state, on_reading
from core.lazy import iter_readings, lazy_hysteresis_control
from core.report import (
    calculate_control,
    clear_resolved_alerts,
    select_control,
    simulate_day,
    weekly_report,
)
from core.service import AlertService, ControlService, ReportService
from core.simulation import combine_reports
from greenhouse.data import read_seed


def controller_input(value=38):
    profile = read_seed()[1][0]
    reading = Reading("r", "soil", "2026-01-01T12:00", value, "a1", "hum_soil")
    rule = Rule(
        "r",
        "hysteresis",
        {
            "profile_id": profile.id,
            "sensor_id": "soil",
            "actuator_id": "pump",
            "side": "low",
            "on": 40,
            "off": 45,
            "min_minutes": 3,
        },
    )
    return profile, reading, rule


# Lab 5: five additional cases.
def test_extra5_filter_rejection_exhausts_without_yielding():
    _, reading, _ = controller_input()
    assert tuple(iter_readings((reading,), lambda r: False)) == ()


def test_extra5_nonmatching_sensor_cannot_switch_pump():
    profile, reading, rule = controller_input()
    reading = replace(reading, sensor_id="another-sensor")
    assert tuple(lazy_hysteresis_control((reading,), profile, (rule,))) == ()


def test_extra5_unrelated_profile_rule_is_ignored():
    profile, reading, rule = controller_input()
    rule = replace(rule, payload={**rule.payload, "profile_id": "other"})
    assert tuple(lazy_hysteresis_control((reading,), profile, (rule,))) == ()


def test_extra5_nonfinite_measurement_is_rejected():
    profile, reading, rule = controller_input(float("nan"))
    with pytest.raises(ValueError, match="finite"):
        tuple(lazy_hysteresis_control((reading,), profile, (rule,)))


def test_extra5_separate_generators_do_not_share_pump_state():
    profile, reading, rule = controller_input()
    first = tuple(lazy_hysteresis_control((reading,), profile, (rule,)))
    second = tuple(lazy_hysteresis_control((reading,), profile, (rule,)))
    assert first == second and first[0].action == "ON"


# Lab 6: five additional cases.
def test_extra6_two_buses_have_independent_states():
    left, right = create_bus(), create_bus()
    left.publish(
        "READING",
        {
            "ts": "2026-01-01T12:00",
            "zone_id": "a1",
            "kind": "temp",
            "value": 31,
        },
    )
    assert not right.state["zones"] and len(left.events) == 1


def test_extra6_repeated_reading_preserves_unrelated_measurement():
    state = initial_state()
    for kind, value in (("hum_soil", 50), ("temp", 31), ("temp", 24)):
        state = on_reading(
            Event(
                "e",
                "2026-01-01T12:00",
                "READING",
                {"zone_id": "a1", "kind": kind, "value": value},
            ),
            state,
        )
    assert state["zones"]["a1"]["temp"] == 24
    assert state["zones"]["a1"]["hum_soil"] == 50


def test_extra6_clearing_unknown_alert_is_safe():
    bus = create_bus()
    bus.publish(
        "ALERT_CLEARED", {"ts": "2026-01-01T12:00", "alert_id": "absent"}
    )
    assert not bus.state["alerts"]


def test_extra6_repeated_device_online_is_idempotent_for_status():
    bus = create_bus()
    for _ in range(2):
        bus.publish(
            "DEVICE_ONLINE", {"ts": "2026-01-01T12:00", "device_id": "D"}
        )
    assert dict(bus.state["devices"]) == {"D": "online"}
    assert len(bus.events) == 2


def test_extra6_invalid_actuation_does_not_commit_event():
    bus = create_bus()
    with pytest.raises(ValueError):
        bus.publish(
            "ACTUATE",
            {"ts": "2026-01-01T12:00", "actuator_id": "P", "action": "BAD"},
        )
    assert not bus.events and not bus.state["commands"]


# Lab 7: five additional cases.
def test_extra7_three_composed_stages_pass_structured_values():
    def select(x):
        return {"n": x}

    def calculate(x):
        return {"n": x["n"] + 2}

    def decide(x):
        return (x["n"],)

    assert compose(decide, calculate, select)(3) == (5,)
    assert pipe(3, select, calculate, decide) == (5,)


def test_extra7_report_accepts_another_aggregation_without_editing_class():
    report = ReportService((lambda c: {**c, "total": 7},))
    assert report.daily_report("2026-01-02") == {
        "date": "2026-01-02",
        "total": 7,
    }


def test_extra7_selector_lists_all_missing_metrics_before_first_reading():
    context = select_control(
        {"zone_id": "house-a", "now": "2026-01-01T00:00"}, read_seed()
    )
    assert len(context["missing_metrics"]) == 5
    assert not calculate_control(context)["operating"]


def test_extra7_empty_alert_stages_return_empty_tuple():
    service = AlertService(
        (), lambda c: {**c, "candidates": ()}, clear_resolved_alerts
    )
    assert service.evaluate_alerts({}) == ()


def test_extra7_injected_service_propagates_stage_error():
    def broken(context):
        raise ValueError("selection failed")

    service = ControlService(broken, lambda c: c, lambda c: ())
    with pytest.raises(ValueError, match="selection failed"):
        service.control_tick("z", "now")


# Lab 8: five additional cases.
def test_extra8_no_requested_days_produces_empty_report():
    report = asyncio.run(weekly_report([]))
    assert report["days"] == () and report["percent_outside"] is None


def test_extra8_weighted_summary_does_not_average_percentages():
    def row(covered, outside):
        return {
            "covered_sensor_minutes": covered,
            "outside_sensor_minutes": outside,
            "reading_count": 1,
            "command_count": 0,
            "alert_count": 0,
        }

    report = combine_reports((row(10, 10), row(90, 0)))
    assert report["percent_outside"] == 10  # Not mean(100%, 0%) = 50%.


def test_extra8_input_order_does_not_change_day_result():
    seed = read_seed()
    normal = asyncio.run(simulate_day(seed[5], seed[6], seed=seed))
    reversed_input = asyncio.run(
        simulate_day(tuple(reversed(seed[5])), seed[6], seed=seed)
    )
    assert normal == reversed_input


def test_extra8_week_preserves_requested_date_order():
    days = ["2026-01-03", "2026-01-02"]
    report = asyncio.run(weekly_report(days))
    assert tuple(r["date"] for r in report["days"]) == tuple(days)
    assert report["reading_count"] == 0 and report["days_with_data"] == 0


def test_extra8_worker_failure_is_not_hidden_in_partial_success(monkeypatch):
    import core.simulation as simulation

    def broken(*args):
        raise RuntimeError("worker failed")

    monkeypatch.setattr(simulation, "simulate_zone", broken)
    seed = read_seed()
    with pytest.raises(RuntimeError, match="worker failed"):
        asyncio.run(simulate_day(seed[5], seed[6], seed=seed))
