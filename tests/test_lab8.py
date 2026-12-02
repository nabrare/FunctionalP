import asyncio
import threading
from dataclasses import replace

import pytest

from core.report import simulate_day, weekly_report
from greenhouse.data import read_seed


def test_simulate_day_integrates_stream_controller_forecast_and_alerts():
    seed = read_seed()
    result = asyncio.run(simulate_day(list(seed[5]), list(seed[6])))
    assert result["reading_count"] == 2000
    assert result["command_count"] == 4 and result["alert_count"] == 28
    assert len(result["zones"]) == 2
    for zone in result["zones"]:
        assert zone["event_count"] == 1002
        assert tuple(c.action for c in zone["commands"]) == ("ON", "OFF")
        assert len(zone["forecasts"]) == 4
        assert all(f["same_cached_object"] for f in zone["forecasts"])


def test_simulation_does_not_modify_caller_lists_or_records():
    seed = read_seed()
    readings, modes = list(seed[5]), list(seed[6])
    before_readings, before_modes = tuple(readings), tuple(modes)
    asyncio.run(simulate_day(readings, modes))
    assert tuple(readings) == before_readings
    assert tuple(modes) == before_modes


def test_simulate_empty_day_has_no_invented_observations():
    result = asyncio.run(simulate_day([], list(read_seed()[6])))
    assert result["zones"] == () and result["reading_count"] == 0
    assert result["percent_outside"] is None


def test_mixed_days_and_duplicate_zone_modes_are_rejected():
    seed = read_seed()
    first = seed[5][0]
    second = replace(first, ts="2026-01-02T06:00")
    with pytest.raises(ValueError, match="one day"):
        asyncio.run(simulate_day([first, second], list(seed[6])))
    with pytest.raises(ValueError, match="one mode"):
        asyncio.run(simulate_day([first], [seed[6][0], seed[6][0]]))


def test_weekly_report_keeps_missing_days_empty_and_weights_coverage():
    result = asyncio.run(weekly_report(["2026-01-01", "2026-01-02"]))
    assert result["days_with_data"] == 1
    assert result["reading_count"] == 2000
    assert result["percent_outside"] == 30.86
    assert result["days"][1]["percent_outside"] is None
    assert result["command_count"] == 4


def test_zone_workers_really_overlap_in_different_threads(monkeypatch):
    import core.simulation as simulation

    gate = threading.Barrier(2, timeout=3)
    workers = set()

    def worker(zone_id, day, readings, modes, seed):
        workers.add(threading.get_ident())
        gate.wait()  # A sequential fake-async implementation cannot pass.
        return {
            "reading_count": 1,
            "command_count": 0,
            "alert_count": 0,
            "covered_sensor_minutes": 1,
            "outside_sensor_minutes": 0,
        }

    monkeypatch.setattr(simulation, "simulate_zone", worker)
    seed = read_seed()
    asyncio.run(simulate_day(seed[5], seed[6], seed=seed))
    assert len(workers) == 2


def test_weekly_days_are_awaited_concurrently(monkeypatch):
    import core.report as report

    async def scenario():
        both_started = asyncio.Event()
        entered = []

        async def fake_day(readings, modes, *, seed=None):
            entered.append(True)
            if len(entered) == 2:
                both_started.set()
            await asyncio.wait_for(both_started.wait(), timeout=3)
            return {
                "reading_count": len(readings),
                "command_count": 0,
                "alert_count": 0,
                "covered_sensor_minutes": 0,
                "outside_sensor_minutes": 0,
            }

        monkeypatch.setattr(report, "simulate_day", fake_day)
        return await report.weekly_report(["2026-01-01", "2026-01-02"])

    assert len(asyncio.run(scenario())["days"]) == 2


def test_weekly_invalid_or_duplicate_dates_fail():
    for days in (["bad"], ["2026-02-30"], ["2026-01-01"] * 2):
        with pytest.raises(ValueError):
            asyncio.run(weekly_report(days))
