from dataclasses import replace

import pytest

from core.ftypes import Either, Maybe
from core.transforms import (
    issue_alert_if_needed,
    reading_pipeline,
    safe_sensor,
    validate_reading,
)
from greenhouse.data import read_seed


def fixture_data():
    _, profiles, _, sensors, _, readings, _, rules = read_seed()
    reading = next(r for r in readings if r.sensor_id == "a1-hum_soil")
    snapshot = {
        "temp": 24,
        "hum_air": 60,
        "hum_soil": 55,
        "light": 6000,
        "co2": 600,
    }
    return profiles[0], sensors, rules, reading, snapshot


def test_maybe_map_bind_and_default_include_zero():
    assert Maybe(0).map(lambda value: value + 1).get_or_else(99) == 1
    assert Maybe(3).bind(lambda value: Maybe(value * 2)).value == 6
    assert Maybe().get_or_else("missing") == "missing"
    empty = Maybe()
    assert empty.map(lambda value: 1 / 0) is empty
    assert empty.bind(lambda value: 1 / 0) is empty


def test_either_success_map_bind_and_default():
    result = (
        Either.right(3)
        .map(lambda value: value + 1)
        .bind(lambda value: Either.right(value * 2))
    )
    assert result.is_right and result.get_or_else(99) == 8
    assert Either.right(0).get_or_else(99) == 0


def test_either_failure_skips_functions_and_preserves_error():
    error = {"message": "Invalid value", "details": [1]}
    result = Either.left(error)
    error["details"].append(2)
    assert result.error["details"] == (1,)
    assert result.map(lambda value: 1 / 0) is result
    assert result.bind(lambda value: 1 / 0) is result
    assert result.get_or_else("fallback") == "fallback"
    with pytest.raises(TypeError):
        result.error["message"] = "changed"


def test_safe_sensor_found_and_missing():
    _, sensors, _, _, _ = fixture_data()
    assert safe_sensor(sensors, "a1-hum_soil").value.id == "a1-hum_soil"
    assert safe_sensor(sensors, "missing").value is None


def test_reading_validation_valid_and_physical_boundaries():
    _, sensors, rules, reading, _ = fixture_data()
    for value in (0, 28, 100):
        result = validate_reading(
            replace(reading, value=value), sensors, rules
        )
        assert result.is_right and result.value.value == value


def test_reading_validation_errors_are_values():
    _, sensors, rules, reading, _ = fixture_data()
    cases = (
        (replace(reading, sensor_id="missing"), "UNKNOWN_SENSOR"),
        (replace(reading, value=101), "OUT_OF_BOUNDS"),
        (replace(reading, value=float("nan")), "BAD_NUMBER"),
        (replace(reading, ts="2026-02-30T12:00"), "BAD_TIME"),
        (replace(reading, kind="temp"), "WRONG_SENSOR"),
    )
    for candidate, code in cases:
        result = validate_reading(candidate, sensors, rules)
        assert not result.is_right and result.error["code"] == code


def test_optional_alert_normal_and_outside_profile_range():
    profile, _, rules, reading, snapshot = fixture_data()
    state = dict(
        snapshot,
        ts=reading.ts,
        zone_id=reading.zone_id,
        sensor_id=reading.sensor_id,
    )
    assert issue_alert_if_needed(state, profile, rules).value is None
    state["hum_soil"] = 28
    assert (
        issue_alert_if_needed(state, profile, rules).value.code
        == "HUM_SOIL_LOW"
    )
    state["hum_soil"] = 55
    state["hum_air"] = 80
    assert (
        issue_alert_if_needed(state, profile, rules).value.code
        == "HUM_AIR_HIGH"
    )


def test_pipeline_creates_new_snapshot_and_alert_without_mutation():
    profile, sensors, rules, reading, snapshot = fixture_data()
    before = snapshot.copy()
    result = reading_pipeline(
        replace(reading, value=28), sensors, rules, profile, snapshot
    )
    assert result.is_right
    updated, alert = result.value
    assert updated["hum_soil"] == 28 and alert.value is not None
    assert snapshot == before and snapshot["hum_soil"] == 55
    with pytest.raises(TypeError):
        updated["hum_soil"] = 99


def test_invalid_reading_skips_snapshot_and_alert_stages(monkeypatch):
    profile, sensors, rules, reading, snapshot = fixture_data()

    def forbidden(*args):
        raise AssertionError("Later stages must not run after Left")

    monkeypatch.setattr("core.transforms.update_snapshot", forbidden)
    monkeypatch.setattr("core.transforms.issue_alert_if_needed", forbidden)
    result = reading_pipeline(
        replace(reading, value=101), sensors, rules, profile, snapshot
    )
    assert not result.is_right and snapshot["hum_soil"] == 55


def test_valid_reading_can_produce_no_alert():
    profile, sensors, rules, reading, snapshot = fixture_data()
    result = reading_pipeline(
        replace(reading, value=55), sensors, rules, profile, snapshot
    )
    assert result.is_right and result.value[1].value is None
