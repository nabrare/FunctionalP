"""Run one lab from the terminal without opening the website."""

import argparse
import json

from app.main import to_json
from core.memo import benchmark_forecast
from core.recursion import collect_descendant_zones, expand_schedule
from core.transforms import (
    by_sensor_kind,
    by_time_range,
    by_zone,
    next_command,
    readings_stats,
)

from .data import read_seed


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--lab", choices=("1", "2", "3", "4", "5", "6", "7", "8"), default="1"
    )
    args = parser.parse_args()
    zones, profiles, devices, sensors, actuators, readings, modes, rules = (
        read_seed()
    )
    if args.lab == "1":
        snapshot = {
            "zone_id": "house-a",
            "temp": 31,
            "hum_air": 60,
            "hum_soil": 28,
            "light": 3000,
            "co2": 600,
            "time": "12:00",
            "ts": "2026-01-01T12:00",
        }
        result = {
            "soil_stats": readings_stats(readings, "hum_soil"),
            "commands": next_command(profiles[0], rules, snapshot),
        }
    elif args.lab == "2":
        selected = tuple(filter(by_zone("a1"), readings))
        selected = tuple(filter(by_sensor_kind("hum_soil"), selected))
        selected = tuple(
            filter(
                by_time_range("2026-01-01T06:00", "2026-01-01T07:00"), selected
            )
        )
        result = {
            "selected_count": len(selected),
            "descendants": collect_descendant_zones(zones, "house-a"),
            "schedule_slots": len(
                expand_schedule(modes[0].schedule, "2026-01-01")
            ),
        }
    elif args.lab == "3":
        result = benchmark_forecast()
    elif args.lab == "4":
        from core.domain import Reading
        from core.transforms import reading_pipeline

        sensor = next(
            sensor for sensor in sensors if sensor.id == "a1-hum_soil"
        )
        reading = Reading(
            "LIVE",
            sensor.id,
            "2026-01-01T12:00",
            28,
            sensor.zone_id,
            sensor.kind,
        )
        snapshot = {
            "temp": 24,
            "hum_air": 60,
            "hum_soil": 55,
            "light": 6000,
            "co2": 600,
        }
        result = reading_pipeline(
            reading, sensors, rules, profiles[0], snapshot
        )

    elif args.lab == "5":
        from .demos_567 import lazy_demo

        result = lazy_demo(command_limit=4)
    elif args.lab == "6":
        from .demos_567 import event_demo

        result = event_demo(
            (
                {
                    "name": "READING",
                    "payload": {
                        "ts": "2026-01-01T12:00",
                        "zone_id": "a1",
                        "kind": "temp",
                        "value": 31,
                    },
                },
                {
                    "name": "ACTUATE",
                    "payload": {
                        "ts": "2026-01-01T12:01",
                        "actuator_id": "a-fan",
                        "action": "ON",
                    },
                },
            )
        )
    elif args.lab == "7":
        from .demos_567 import services_demo

        result = services_demo()

    else:
        from .lab8 import main as run_lab8

        run_lab8()
        return

    print(json.dumps(to_json(result), indent=2))


if __name__ == "__main__":
    main()
