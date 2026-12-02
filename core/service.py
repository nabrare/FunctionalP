"""Lab 7: thin facades; business decisions live in injected pure functions."""

from .compose import compose, pipe
from .domain import Alert, Command, freeze_payload


class ControlService:
    def __init__(self, selectors, calculators, deciders):
        self._run = compose(deciders, calculators, selectors)

    def control_tick(self, zone_id: str, now: str) -> tuple[Command, ...]:
        return self._run({"zone_id": zone_id, "now": now})


class AlertService:
    def __init__(self, rules, raiser, clearer):
        self._rules = rules
        self._run = compose(clearer, raiser)

    def evaluate_alerts(self, snapshot: dict) -> tuple[Alert, ...]:
        return self._run(
            {"snapshot": freeze_payload(snapshot), "rules": self._rules}
        )


class ReportService:
    def __init__(self, aggregators):
        self._steps = tuple(aggregators)

    def daily_report(self, date: str) -> dict:
        return pipe({"date": date}, *self._steps)
