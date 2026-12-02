"""Lab 6 entry point; implementation remains in the required core modules."""

import json

from app.main import to_json
from core.frp import EventBus, create_bus

from .demos_567 import event_demo

__all__ = ["EventBus", "create_bus"]


def main():
    print(
        json.dumps(
            to_json(
                event_demo(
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
                    )
                )
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
