"""Lab 7 entry point; implementation remains in the required core modules."""

import json

from app.main import to_json
from core.compose import compose, pipe
from core.service import AlertService, ControlService, ReportService

from .demos_567 import services_demo

__all__ = [
    "compose",
    "pipe",
    "AlertService",
    "ControlService",
    "ReportService",
]


def main():
    print(json.dumps(to_json(services_demo()), indent=2))


if __name__ == "__main__":
    main()
