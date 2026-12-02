import pytest

from core.domain import Reading, Zone
from core.recursion import collect_descendant_zones, expand_schedule
from core.transforms import by_sensor_kind, by_time_range, by_zone, in_schedule
from greenhouse.data import read_seed


def test_zone_closures_remember_independent_values():
    a = by_zone("a1")
    b = by_zone("b1")
    sample = Reading("r", "s", "2026-01-01T06:00", 50, "a1", "hum_soil")
    assert a(sample) and not b(sample)


def test_sensor_kind_predicate_for_sensors_and_readings():
    _, _, _, sensors, _, readings, _, _ = read_seed()
    predicate = by_sensor_kind("hum_soil")
    assert len(tuple(filter(predicate, sensors))) == 8
    assert len(tuple(filter(predicate, readings))) == 800


def test_time_closure_includes_boundaries_and_rejects_reversed_dates():
    predicate = by_time_range("2026-01-01T06:00:00", "2026-01-01T07:00")
    sample = Reading("r", "s", "2026-01-01T06:00", 50, "a1", "hum_soil")
    assert predicate(sample)
    assert not by_time_range("2026-01-01T07:00", "2026-01-01T08:00")(sample)
    with pytest.raises(ValueError):
        by_time_range("2026-01-02", "2026-01-01")


def test_three_predicates_work_together():
    readings = read_seed()[5]
    selected = tuple(filter(by_zone("a1"), readings))
    selected = tuple(filter(by_sensor_kind("hum_soil"), selected))
    selected = tuple(
        filter(by_time_range("2026-01-01T06:00", "2026-01-01T07:00"), selected)
    )
    assert len(selected) == 13


def test_recursive_descendants_seed_and_leaf():
    zones = read_seed()[0]
    assert collect_descendant_zones(zones, "house-a") == (
        "a1",
        "a2",
        "a3",
        "a4",
    )
    assert collect_descendant_zones(zones, "a1") == ()
    assert collect_descendant_zones(zones, "missing") == ()


def test_recursive_descendants_deeper_tree_and_no_input_changes():
    zones = (
        Zone("root", "Root", None),
        Zone("child", "Child", "root"),
        Zone("leaf", "Leaf", "child"),
        Zone("other", "Other", None),
    )
    assert collect_descendant_zones(zones, "root") == ("child", "leaf")
    assert zones[2].parent_id == "child"


def test_recursive_schedule_empty_multiple_windows_and_overlap():
    assert expand_schedule((), "2026-01-01") == ()
    slots = expand_schedule(
        (("06:00", "06:02"), ("06:01", "06:03")), "2026-01-01"
    )
    assert slots == (
        "2026-01-01T06:00",
        "2026-01-01T06:01",
        "2026-01-01T06:02",
    )
    assert len(expand_schedule((("06:00", "22:00"),), "2026-01-01")) == 960


def test_schedule_boundaries_and_overnight():
    schedule = (("23:59", "00:01"),)
    assert in_schedule("23:59", schedule)
    assert in_schedule("00:00", schedule)
    assert not in_schedule("00:01", schedule)
    assert len(expand_schedule(schedule, "2026-01-01")) == 2
    with pytest.raises(ValueError):
        expand_schedule((("25:00", "26:00"),), "2026-01-01")
