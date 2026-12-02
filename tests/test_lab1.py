from dataclasses import FrozenInstanceError

import pytest

from core.domain import Command, Reading, Rule
from core.transforms import load_seed, next_command, readings_stats
from greenhouse.data import SEED_PATH, read_seed


def reading(value, kind="temp"):
    return Reading("r", "s", "2026-01-01T12:00", value, "a1", kind)


def snapshot(**changes):
    result = {
        "temp": 31,
        "hum_air": 60,
        "hum_soil": 28,
        "light": 3000,
        "co2": 600,
        "time": "12:00",
    }
    result.update(changes)
    return result


def test_seed_meets_required_counts_and_references():
    zones, profiles, devices, sensors, actuators, readings, modes, rules = (
        load_seed(str(SEED_PATH))
    )
    assert 2 <= sum(zone.parent_id is None for zone in zones) <= 3
    assert sum(zone.parent_id is not None for zone in zones) >= 8
    assert 12 <= len(sensors) <= 20
    assert 6 <= len(actuators) <= 10
    assert len(readings) >= 1500 and len(profiles) == 2
    assert 8 <= len(rules) <= 12
    assert all(isinstance(group, tuple) for group in read_seed())
    device_ids = {device.id for device in devices}
    sensor_ids = {sensor.id for sensor in sensors}
    actuator_ids = {actuator.id for actuator in actuators}
    assert all(sensor.device_id in device_ids for sensor in sensors)
    assert all(reading.sensor_id in sensor_ids for reading in readings)
    assert all(
        rule.payload["actuator_id"] in actuator_ids
        for rule in rules
        if rule.kind == "range"
    )
    assert len({reading.id for reading in readings}) == len(readings)


def test_frozen_record_and_nested_payload():
    with pytest.raises(FrozenInstanceError):
        reading(24).value = 99
    original = {"reason": "low", "details": [1, 2]}
    command = Command("c", "pump", "12:00", "ON", original)
    original["details"].append(3)
    assert command.payload["details"] == (1, 2)
    with pytest.raises(TypeError):
        command.payload["reason"] = "high"


def test_statistics_filter_parameter_and_known_values():
    data = (reading(20), reading(30), reading(50, "hum_soil"))
    assert readings_stats(data, "temp") == {
        "min": 20,
        "max": 30,
        "avg": 25,
        "count": 2,
    }
    assert data[0].value == 20


def test_statistics_empty_and_single_value():
    assert readings_stats((), "temp") == {
        "min": None,
        "max": None,
        "avg": None,
        "count": 0,
    }
    assert readings_stats((reading(24),), "temp")["avg"] == 24


def test_control_commands_are_repeatable_and_preserve_snapshot():
    _, profiles, _, _, _, _, _, rules = read_seed()
    state = snapshot()
    before = state.copy()
    commands = next_command(profiles[0], rules, state)
    assert tuple(command.actuator_id for command in commands) == (
        "a-fan",
        "a-pump",
        "a-lamp",
    )
    assert commands == next_command(profiles[0], rules, state)
    assert state == before


def test_control_boundaries_and_normal_snapshot():
    _, profiles, _, _, _, _, _, rules = read_seed()
    assert (
        next_command(
            profiles[0], rules, snapshot(temp=28, hum_soil=40, light=5000)
        )
        == ()
    )
    assert (
        next_command(
            profiles[0], rules, snapshot(temp=18, hum_soil=70, light=5000)
        )
        == ()
    )


def test_profile_changes_temperature_decision():
    _, profiles, _, _, _, _, _, rules = read_seed()
    state = snapshot(temp=26, hum_soil=60, light=6000)
    assert next_command(profiles[0], rules, state) == ()
    assert next_command(profiles[1], rules, state)[0].actuator_id == "b-fan"


def test_repeated_rules_do_not_duplicate_actuator_commands():
    _, profiles, _, _, _, _, _, rules = read_seed()
    duplicate = Rule("extra", "range", rules[0].payload)
    commands = next_command(profiles[0], rules + (duplicate,), snapshot())
    ids = tuple(command.actuator_id for command in commands)
    assert ids.count("a-fan") == 1
