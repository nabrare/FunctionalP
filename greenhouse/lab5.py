"""Lab 5 entry point; implementation remains in the required core modules."""

import json

from app.main import to_json
from core.lazy import iter_readings, lazy_hysteresis_control

from .demos_567 import lazy_demo

__all__ = ["iter_readings", "lazy_hysteresis_control"]


def main():
    print(json.dumps(to_json(lazy_demo(command_limit=4)), indent=2))


if __name__ == "__main__":
    main()
