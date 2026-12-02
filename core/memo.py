"""Lab 3: recursive exponential smoothing with an LRU cache."""

import json
from datetime import datetime, timedelta
from functools import lru_cache
from math import isfinite
from time import perf_counter_ns

from .domain import Mode, Reading
from .transforms import in_schedule


def forecast_key(zone_id: str, day: str, window: int, profile_id: str) -> str:
    return json.dumps((zone_id, day, window, profile_id))


def smooth_part(values, start, end, previous, alpha):
    """Split large ranges; calculate small ranges with an ordinary loop."""
    if end - start <= 32:
        result = ()
        for index in range(start, end):
            previous = alpha * values[index] + (1 - alpha) * previous
            result = result + (previous,)
        return result, previous

    middle = (start + end) // 2
    left, last_left = smooth_part(values, start, middle, previous, alpha)
    right, last_right = smooth_part(values, middle, end, last_left, alpha)
    return left + right, last_right


@lru_cache(maxsize=16)
def soil_humidity_forecast(
    key: str,
    readings_idx: tuple[Reading, ...],
    window: int = 60,
    modes: tuple[Mode, ...] = (),
) -> tuple[float, ...]:
    """Forecast next-slot moisture from ordered soil readings and watering."""
    if not key or window < 1:
        raise ValueError("Use a nonempty key and a positive window")
    if not readings_idx:
        return ()
    zone_id = readings_idx[0].zone_id
    values = []  # A new local builder; input readings are never changed.
    for reading in readings_idx:
        if reading.kind != "hum_soil" or reading.zone_id != zone_id:
            raise ValueError("Use soil readings from one zone")
        if not isfinite(reading.value) or not 0 <= reading.value <= 100:
            raise ValueError("Soil humidity must be between 0 and 100")
        time = reading.ts[11:16]
        watering = any(
            mode.zone_id == zone_id and in_schedule(time, mode.schedule)
            for mode in modes
        )
        adjusted = min(100.0, reading.value + (5.0 if watering else 0.0))
        values.append(adjusted)
    values = tuple(values)
    alpha = 2.0 / (window + 1)
    tail, _ = smooth_part(values, 1, len(values), values[0], alpha)
    return (values[0],) + tail


def synthetic_readings(
    zone_id: str, day: str, count: int = 10_000
) -> tuple[Reading, ...]:
    """10,000 observations at eight-second intervals fit within one day."""
    origin = datetime.fromisoformat(day)
    return tuple(
        Reading(
            f"S{index}",
            "synthetic-soil",
            (origin + timedelta(seconds=index * 8)).isoformat(),
            65.0 - (index % 120) * 0.25,
            zone_id,
            "hum_soil",
        )
        for index in range(count)
    )


def benchmark_forecast(
    zone_id="house-a",
    window=60,
    irrigation=True,
    day="2026-01-01",
    profile_id="tomato",
) -> dict:
    """Keep the clock and cache inspection outside the pure calculation."""
    readings = synthetic_readings(zone_id, day)
    modes = ()
    if irrigation:
        modes = (
            Mode(
                "watering",
                zone_id,
                profile_id,
                (("06:30", "06:40"), ("18:30", "18:40")),
            ),
        )
    key = forecast_key(zone_id, day, window, profile_id)
    args = (key, readings, window, modes)

    start = perf_counter_ns()
    uncached = soil_humidity_forecast.__wrapped__(*args)
    uncached_ms = (perf_counter_ns() - start) / 1_000_000

    soil_humidity_forecast(*args)  # Ensure the result is in the cache.
    hits_before = soil_humidity_forecast.cache_info().hits
    start = perf_counter_ns()
    cached = soil_humidity_forecast(*args)
    cached_ms = (perf_counter_ns() - start) / 1_000_000

    return {
        "key": key,
        "reading_count": len(readings),
        "window": window,
        "irrigation": irrigation,
        "uncached_ms": uncached_ms,
        "cached_ms": cached_ms,
        "equal_results": uncached == cached,
        "cache_hit": soil_humidity_forecast.cache_info().hits > hits_before,
        "last_forecast": cached[-1],
        "preview": cached[-10:],
    }
