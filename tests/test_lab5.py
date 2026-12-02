from dataclasses import replace
from itertools import islice

import pytest

from core.domain import PlantProfile, Reading, Rule
from core.lazy import iter_readings, lazy_hysteresis_control

PROFILE = PlantProfile(
    "tomato", "Tomato", (18, 28), (50, 70), (40, 70), (400, 1200), 5000
)


def samples(values):
    return tuple(
        Reading(
            str(i), "soil", f"2026-01-01T12:{i:02d}", value, "a1", "hum_soil"
        )
        for i, value in enumerate(values)
    )


def rule(**changes):
    settings = {
        "profile_id": "tomato",
        "sensor_id": "soil",
        "actuator_id": "pump",
        "side": "low",
        "on": 40,
        "off": 45,
        "min_minutes": 3,
    }
    return Rule("water", "hysteresis", {**settings, **changes})


def test_iter_readings_is_lazy_and_filters():
    seen = []
    readings = samples((38, 41, 46))

    def source():
        for reading in readings:
            seen.append(reading.id)
            yield reading

    stream = iter_readings(source(), lambda r: r.value >= 40)
    assert seen == []
    assert next(stream) == readings[1]
    assert seen == ["0", "1"]


def test_taking_two_commands_does_not_read_the_whole_stream():
    seen = []

    def source():
        for reading in samples((38, 41, 46, 46, 39, 39, 39, 47, 47, 47)):
            seen.append(reading.id)
            yield reading

    controller = lazy_hysteresis_control(source(), PROFILE, (rule(),))
    assert seen == []
    first = tuple(islice(controller, 2))
    assert tuple(c.action for c in first) == ("ON", "OFF")
    assert seen == ["0", "1", "2", "3"]
    assert tuple(c.action for c in controller) == ("ON", "OFF")


def test_minimum_interval_and_no_duplicate_actions():
    readings = samples((38, 41, 46, 46, 39, 39, 39, 47, 47, 47))
    commands = tuple(lazy_hysteresis_control(readings, PROFILE, (rule(),)))
    assert tuple(c.ts[-5:] for c in commands) == (
        "12:00",
        "12:03",
        "12:06",
        "12:09",
    )
    assert tuple(c.action for c in commands) == ("ON", "OFF", "ON", "OFF")
    assert readings[0].value == 38


def test_deadband_retains_state_and_boundaries_switch():
    commands = tuple(
        lazy_hysteresis_control(
            samples((40, 41, 44, 42, 45)), PROFILE, (rule(min_minutes=0),)
        )
    )
    assert tuple(c.action for c in commands) == ("ON", "OFF")
    assert commands[-1].ts.endswith("12:04")


def test_high_side_hysteresis():
    commands = tuple(
        lazy_hysteresis_control(
            samples((29, 27, 26)),
            PROFILE,
            (rule(side="high", on=28, off=26, min_minutes=0),),
        )
    )
    assert tuple(c.action for c in commands) == ("ON", "OFF")


def test_each_actuator_has_independent_switch_state():
    readings = samples((38, 29, 46, 26))
    readings = (
        readings[0],
        replace(readings[1], sensor_id="temp"),
        readings[2],
        replace(readings[3], sensor_id="temp"),
    )
    rules = (
        rule(min_minutes=0),
        rule(
            sensor_id="temp",
            actuator_id="fan",
            side="high",
            on=28,
            off=26,
            min_minutes=0,
        ),
    )
    commands = tuple(lazy_hysteresis_control(readings, PROFILE, rules))
    assert tuple((c.actuator_id, c.action) for c in commands) == (
        ("pump", "ON"),
        ("fan", "ON"),
        ("pump", "OFF"),
        ("fan", "OFF"),
    )


def test_empty_unmatched_and_other_profile():
    assert tuple(iter_readings(samples((40,)), lambda r: False)) == ()
    assert tuple(lazy_hysteresis_control((), PROFILE, (rule(),))) == ()
    assert (
        tuple(
            lazy_hysteresis_control(
                samples((38,)), PROFILE, (rule(profile_id="lettuce"),)
            )
        )
        == ()
    )


def test_invalid_config_and_unsorted_stream():
    for bad in (rule(on=50, off=45), rule(min_minutes=-1), rule(side="bad")):
        with pytest.raises(ValueError):
            tuple(lazy_hysteresis_control(samples((38,)), PROFILE, (bad,)))
    with pytest.raises(ValueError):
        tuple(
            lazy_hysteresis_control(samples((38,)), PROFILE, (rule(), rule()))
        )
    with pytest.raises(ValueError):
        tuple(
            lazy_hysteresis_control(
                tuple(reversed(samples((38, 46)))), PROFILE, (rule(),)
            )
        )
