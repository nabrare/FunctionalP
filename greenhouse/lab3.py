"""Lab 3 entry point. The required implementation is in core/memo.py.

Run from the project root: python -m greenhouse.lab3
"""

from core.memo import (
    benchmark_forecast,
    forecast_key,
    smooth_part,
    soil_humidity_forecast,
    synthetic_readings,
)

__all__ = [
    "benchmark_forecast",
    "forecast_key",
    "smooth_part",
    "soil_humidity_forecast",
    "synthetic_readings",
]


def main():
    """Calculate a forecast and print the actual cache measurements."""
    result = benchmark_forecast()
    print("Lab 3: recursive soil humidity forecast and caching")
    print(f"Readings processed: {result['reading_count']}")
    print(f"Immutable identifying key: {result['key']}")
    print(f"Without cache: {result['uncached_ms']:.3f} ms")
    print(f"Cache hit: {result['cached_ms']:.3f} ms")
    print(f"Cache hit confirmed: {result['cache_hit']}")
    print(f"Results are equal: {result['equal_results']}")
    print(f"Last forecast: {result['last_forecast']:.2f}%")


if __name__ == "__main__":
    main()
