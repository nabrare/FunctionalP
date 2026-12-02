"""Lab 8 terminal launcher; async implementation is in core/report.py."""

import asyncio
import json
from datetime import date, timedelta

from app.main import to_json
from core.report import simulate_day, weekly_report

__all__ = ["simulate_day", "weekly_report"]


def main():
    start = date(2026, 1, 1)
    days = [(start + timedelta(days=i)).isoformat() for i in range(7)]
    print(json.dumps(to_json(asyncio.run(weekly_report(days))), indent=2))


if __name__ == "__main__":
    main()
