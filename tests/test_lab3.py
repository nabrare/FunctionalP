from dataclasses import replace

import pytest

from core.domain import Mode, Reading
from core.memo import (
    benchmark_forecast,
    forecast_key,
    soil_humidity_forecast,
    synthetic_readings,
)


@pytest.fixture(autouse=True)
def reset_cache():
    soil_humidity_forecast.cache_clear()
    yield
    soil_humidity_forecast.cache_clear()


def samples(*values):
    return tuple(
        Reading(
            str(index),
            "soil",
            f"2026-01-01T06:{index:02d}",
            value,
            "house-a",
            "hum_soil",
        )
        for index, value in enumerate(values)
    )


def test_forecast_matches_hand_calculation():
    assert soil_humidity_forecast("hand", samples(20, 40, 60), 3) == (
        20,
        30,
        45,
    )


def test_empty_single_and_window_one():
    assert soil_humidity_forecast("empty", ()) == ()
    assert soil_humidity_forecast("single", samples(42)) == (42,)
    assert soil_humidity_forecast("instant", samples(20, 40), 1) == (20, 40)


def test_irrigation_schedule_and_clipping_preserve_input():
    readings = samples(98, 98, 98)
    mode = Mode("water", "house-a", "tomato", (("06:01", "06:02"),))
    assert soil_humidity_forecast("wet", readings, 1, (mode,)) == (98, 100, 98)
    assert readings[1].value == 98


def test_cache_reuses_same_result():
    readings = samples(20, 40)
    first = soil_humidity_forecast("same", readings, 3)
    assert soil_humidity_forecast("same", readings, 3) is first
    assert soil_humidity_forecast.cache_info().hits == 1


def test_changed_readings_window_key_or_mode_causes_miss():
    readings = samples(20, 40)
    first = soil_humidity_forecast("key", readings, 3)
    changed = (readings[0], replace(readings[1], value=60))
    assert soil_humidity_forecast("key", changed, 3) != first
    assert soil_humidity_forecast("key", readings, 1) != first
    mode = Mode("water", "house-a", "tomato", (("06:00", "07:00"),))
    assert soil_humidity_forecast("key", readings, 3, (mode,)) != first
    soil_humidity_forecast("other", readings, 3)
    assert soil_humidity_forecast.cache_info().misses == 5


def test_invalid_forecast_inputs():
    for value in (-1, 101, float("nan"), float("inf")):
        with pytest.raises(ValueError):
            soil_humidity_forecast("bad", samples(value))
    with pytest.raises(ValueError):
        soil_humidity_forecast("bad", samples(20), 0)
    with pytest.raises(ValueError):
        soil_humidity_forecast("", samples(20))
    with pytest.raises(ValueError):
        soil_humidity_forecast(
            "mixed",
            samples(20) + (replace(samples(40)[0], zone_id="house-b"),),
        )


def test_ten_thousand_forecasts_match_independent_loop():
    readings = synthetic_readings("house-a", "2026-01-01")
    actual = soil_humidity_forecast("large", readings)
    expected = [readings[0].value]
    for reading in readings[1:]:
        expected.append((2 / 61) * reading.value + (1 - 2 / 61) * expected[-1])
    assert len(actual) == 10_000
    assert actual == pytest.approx(expected)
    assert all(reading.ts.startswith("2026-01-01") for reading in readings)


def test_real_benchmark_and_key_components():
    key = forecast_key("house-a", "2026-01-01", 60, "tomato")
    assert key != forecast_key("house-a", "2026-01-01", 30, "tomato")
    result = benchmark_forecast()
    assert result["reading_count"] == 10_000
    assert result["cache_hit"] and result["equal_results"]
    assert result["uncached_ms"] > 0 and result["cached_ms"] > 0
