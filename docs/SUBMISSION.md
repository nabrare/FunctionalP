# Submission guide

Open the existing project checkout in VS Code and copy this package's contents into it. Do not remove your environment or Git history. Run tests and style checks first.

For the complete rebuild:

```powershell
git switch -c rebuild-labs-1-4
git add .
git commit -m "Rebuild greenhouse Labs 1-4 to the assignment requirements"
git push -u origin rebuild-labs-1-4
```

Open a PR on GitHub. The assignment's per-lab naming is lab-01 through lab-04; follow the teacher's existing submission process for labs already presented. Avoid claiming that a complete rebuild PR is automatically four separate lab PRs.

## Lab 1 PR description and recording

Implemented frozen domain records, the required seed counts, pure command selection and map/filter/reduce statistics. Verify in Overview → Load seed, Data and Functional Core. Tests: test_lab1.py.

Recording: show data counts (30 seconds), explain the three statistics operations (30 seconds), calculate commands (30 seconds), show passing Lab 1 tests (30 seconds).

## Lab 2 PR description and recording

Implemented captured predicates for zone, sensor type and time period, plus recursive descendant collection and schedule expansion. Verify in Pipelines. Tests: test_lab2.py.

Recording: change the three filters (45 seconds), show descendants and 960 schedule slots (45 seconds), show tests (30 seconds).

## Lab 3 PR description and recording

Implemented recursive exponential smoothing with immutable LRU-cache arguments. Real timings compare full computation and a cache hit on 10,000 readings, with equal output values. Verify in Reports → Soil forecast (cached). Tests: test_lab3.py.

Recording: explain the smoothing formula (30 seconds), measure timings (45 seconds), change window/watering (15 seconds), show tests (30 seconds).

## Lab 4 PR description and recording

Implemented Maybe/Either with map, bind and get_or_else; safe sensor lookup, reading validation and an optional alert. The reading pipeline returns errors as values and skips later stages after failure without try/except. Verify in Functional Core → Lab 4 and Reports. Tests: test_lab4.py.

Recording: show accepted 28 with alert, accepted 55 without alert, rejected 101 and missing sensor (75 seconds), explain bind skipping later steps (15 seconds), show tests (30 seconds).

## Lab 5 PR description and recording — lab-05

Implemented lazy reading selection and streaming hysteresis control with separate ON/OFF thresholds and a minimum interval per actuator. View code alone materializes the requested commands. Pipelines and Reports show partial consumption. Tests: test_lab5.py (8).

Two-minute outline: generator/yield (30 sec), hysteresis and timer (30 sec), 2-command versus 4-command UI result (40 sec), tests (20 sec).

## Lab 6 PR description and recording — lab-06

Implemented EventBus subscribe/publish and seven event types with pure immutable state updates. Async/FRP shows reactive zone, alert, device, mode and command panels. Request-local replay keeps demonstrations independent. Tests: test_lab6.py (9).

Two-minute outline: subscribe/publish and handler (40 sec), Reading/Alert/Clear/Offline/Online buttons (60 sec), tests (20 sec).

## Lab 7 PR description and recording — lab-07

Implemented compose/pipe and injected ControlService, AlertService and ReportService facades. Pure stages select readings, calculate decisions, maintain alerts and report time outside targets with labeled replay counts. Core and Reports expose intermediate results. Tests: test_lab7.py (8).

Two-minute outline: compose and injection (35 sec), control stages and one current command (35 sec), daily report coverage and replay counts (30 sec), tests (20 sec).

The new-lab update has not been pushed and no PRs or videos have been created. Use the teacher's requested branch/PR process; one combined update does not automatically become three separate PRs.


## Final Lab 7 check — lab-07

Retained compose/pipe and injected Control, Alert and Report facades with pure stages. Verified original daily counts, stage ordering, empty coverage and replacement dependencies. Main website: Functional Core → Lab 7 → Reports. Tests: test_lab7.py plus extra7 cases in test_independent_5_8.py.

Two-minute recording: compose order (20s), injected facade and its three pure stages (40s), default current tick and daily report (40s), passing tests (20s).

## Lab 8 PR description — lab-08

Implemented async day and weekly reports with asyncio.gather and thread-backed zone workers. Connected READING events, lazy hysteresis pump control, cached soil forecasts, alert services and time-weighted weekly reporting. Async/FRP provides a one-click replay; Reports shows its table/chart and empty dates. Added real concurrency tests and twenty independent-work checks across Labs 5–8. Full suite: 102 passing tests.

Two-minute recording: gather/await/to_thread (30s), the zone worker's earlier-lab calls (30s), Run weekly integration and explain 4 transitions/28 alerts/missing days (40s), passing concurrency and integration tests (20s).

Publish using the teacher's required per-lab PR process. This package has not been pushed and no recordings were fabricated.
