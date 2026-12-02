# Greenhouse Management — Labs 1 to 8

Topic 17, Functional Programming. Author: Dzhanadulla Nabiy.

A classroom greenhouse simulation. It contains all eight labs in the assignment skeleton. The existing green website, burger menu, cards and forms are retained. Python performs the lab calculations; JavaScript displays their results.

## Start on Windows in VS Code

Open the project folder containing this README. For a fresh installation:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
```

Start the application:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000. Press Ctrl+C in the terminal to stop it.
The original `uvicorn greenhouse.api:app --reload` command also works.
On Linux/macOS use `python3 -m venv .venv`, then `.venv/bin/python` for the commands.

## Required skeleton

| Path | Purpose |
|---|---|
| `app/main.py` | Canonical FastAPI entry point and request validation |
| `core/domain.py` | Frozen Zone, PlantProfile, Device, Sensor, Actuator, Reading, Mode, Command, Rule, Alert and Event |
| `core/transforms.py` | Lab 1 statistics/control, Lab 2 predicates and Lab 4 safe operations/pipeline |
| `core/recursion.py` | Lab 2 recursive descendant and schedule algorithms |
| `core/memo.py` | Lab 3 recursive forecast, cache and measured benchmark |
| `core/ftypes.py` | Lab 4 Maybe and Either with map, bind and get_or_else |
| `core/lazy.py`, `frp.py`, `compose.py`, `service.py`, `report.py` | Labs 5–7 generators, events, composition, service facades and daily reporting |
| `data/seed.json` | 2 top-level greenhouses, 8 beds, 20 sensors, 8 actuators, 2,000 readings, 2 profiles, 12 rules |
| `web/` | HTML, CSS and JavaScript with the required eight menu screens |
| `tests/` | Lab and API tests |
| `greenhouse/` | Terminal demos, seed path and compatibility imports for old launch commands |
| `docs/Greenhouse_Labs_1_4_Study_Guide.docx` | Separate study document with topics, code explanations, worked examples and note prompts |
| `docs/REQUIREMENTS.md` | Checklist linking the requirements to source and UI |
| `docs/SUBMISSION.md` | PR descriptions and two-minute recording outlines |
| `docs/LAB*_OUTPUT.json` | Actual demonstration output |
| `docs/VERIFICATION.txt` | Captured checks and test results |

## Lab functions and navigation

**Lab 1:** `load_seed(path)`, `readings_stats(readings, kind)` and `next_command(profile, rules, snapshot)` in transforms. Overview loads seed and shows count/min/max/average. Data shows records. Functional Core calculates commands.

**Lab 2:** `by_zone(zone_id)`, `by_sensor_kind(kind)`, `by_time_range(start, end)` in transforms; `collect_descendant_zones(zones, root_id)` and `expand_schedule(schedule, day)` in recursion. Pipelines provides all three filters, descendants and minute operating slots.

**Lab 3:** `soil_humidity_forecast(key, readings_idx, window=60, modes=())` in memo. Reports → Soil forecast (cached) measures a full computation and a warmed cache hit on 10,000 readings. Pipelines links to it.

**Lab 4:** Maybe/Either in ftypes; `safe_sensor(sensors, sid)`, `validate_reading(r, sensors, rules)`, `issue_alert_if_needed(snapshot, profile, rules)` and `reading_pipeline(...)` in transforms. Functional Core → Safe reading pipeline accepts a reading, creates a new snapshot and checks an optional alert. Reports displays the latest pipeline result. Domain failures return containers; the pipeline has no try/except.

## Demonstrate Labs 1–4

1. Overview: click Load seed. Show counts and all five parameter-statistic rows.
2. Functional Core: default Tomato snapshot produces fan, pump and lamp commands. Manual retains recommendations but simulates no commands. At 23:00 the operating window is closed.
3. Pipelines: Greenhouse A + soil humidity + default period selects 400 readings. Bed A1 ending at 07:00 selects 13. The 06:00–22:00 schedule expands into 960 minute slots.
4. Reports: Measure forecast. Show 10,000 readings, real timings, a cache hit and equal results. Change the window or watering and rerun.
5. Functional Core → Lab 4: sensor `a1-hum_soil`, value 28 → accepted with low-soil alert. Value 55 → accepted with no alert. Value 101 → Left/error; snapshot unchanged. Sensor `missing` → absent sensor/error. Inspect the same result in Reports.

## Terminal checks

```powershell
.\.venv\Scripts\python.exe -m greenhouse.demo --lab 1
.\.venv\Scripts\python.exe -m greenhouse.demo --lab 2
.\.venv\Scripts\python.exe -m greenhouse.demo --lab 3
.\.venv\Scripts\python.exe -m greenhouse.demo --lab 4
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m black --check .
```

For individual test names use `-v`, for example `python -m pytest tests/test_lab4.py -v`.

## Important implementation details

- Core collections are tuples. Frozen dataclasses prevent field assignment. Payload dictionaries are copied into read-only mappings, with nested lists converted to tuples. Helpers may use new local builders, but they do not mutate caller input. JSON dictionaries/lists are created at the web boundary.
- The PDF's reading fields are retained. The loader additionally resolves `zone_id` and `kind` from each sensor for simple one-argument predicates. Sensor/actuator records also include their resolved zone.
- `load_seed` is I/O. Statistics, command selection, predicates, recursion and pipeline results are deterministic calculations. Timing and cache inspection are kept in the benchmark.
- There are eight control range rules and four physical-validation rules, 12 total. Validation accepts soil humidity 28 within 0–100%; the crop profile can still flag it below the Tomato target of 40–70%. Each snapshot check returns the first applicable alert, matching Maybe[Alert].
- Operating windows are start-inclusive/end-exclusive. Time filters include both boundaries. Overnight schedules select operating minutes on the requested calendar day. The input hierarchy must be acyclic.
- Forecasts use exponential smoothing with alpha = 2/(window+1), a sample span rather than an exact moving-average window. The synthetic benchmark uses eight-second intervals and fits 10,000 readings in the selected day. Watering adds a simulated five percentage points during two ten-minute windows, clipped to 100%.
- Cache keys include all function arguments. Up to 16 combinations are stored per process; restart clears them. A cache hit still hashes readings. Timing varies by machine and load.
- Maybe represents missing data with value None. Either stores a successful value or a read-only error. map transforms a successful value; bind connects a function that returns another container; get_or_else supplies a fallback. Errors skip snapshot updates and alert checks.
- Async/FRP now demonstrates Lab 6 event updates. Lab 8 adds concurrent day/zone simulation and weekly reporting. The project is a simulation with no database or physical device control.

## Contribution and submission

Dzhanadulla Nabiy: greenhouse project. Labs 5–7 extend the existing domain, dataset, API/UI and tests. If submitting with a team, add actual teammates and their real contributions. The assignment requests 2–3 students; this package does not invent team members.

Repository: https://github.com/nabrare/greenhouse_projectFP.
The assignment requests a separate per-lab PR (`lab-01` through `lab-07`) and a two-minute recording for each. Code, descriptions and recording outlines are provided here; GitHub publication and recordings are separate actions.

For the new labs, follow `docs/INTEGRATION_LABS_5_6_7.md`. Keep your existing environment and Git repository. See SUBMISSION.md for the commands and PR text.

## Labs 5–7

- **Lab 5:** `core/lazy.py` — lazy reading generator and hysteresis control with minimum time between changes. Website: Pipelines → Lab 5, then Reports.
- **Lab 6:** `core/frp.py` — event bus and pure subscribers. Website: Async/FRP → publish the seven event types, inspect panels and reset.
- **Lab 7:** `core/compose.py`, `core/service.py`, `core/report.py` — compose/pipe, injected service facades and daily report. Website: Functional Core → Lab 7, then Reports.

Read `docs/LABS_5_6_7_GUIDE.md` for topics, main code snippets, connections and teacher demonstrations. The existing Word guide covers Labs 1–4 only.

```powershell
.\.venv\Scripts\python.exe -m greenhouse.lab5
.\.venv\Scripts\python.exe -m greenhouse.lab6
.\.venv\Scripts\python.exe -m greenhouse.lab7
.\.venv\Scripts\python.exe -m pytest -q
```

Verified result: **102 passing tests**. Runtime dependencies are unchanged. Daily report counts are a replay of recorded readings, not device history. Missing snapshot metrics are listed in the Lab 7 output; neutral profile values fill them for the classroom demonstration.


## Labs 7 and 8 — latest update

Lab 7 already existed in the previous package and has been retained and reverified. Its facade return annotations now name Command and Alert tuples explicitly. Main code: `core/compose.py`, `core/service.py`, daily stages in `core/report.py`.

Lab 8 adds `async simulate_day(readings: list[Reading], modes: list[Mode]) -> dict` and `async weekly_report(days: list[str]) -> dict` in `core/report.py`. An optional keyword-only seed is available for reuse/testing. `core/simulation.py` contains the zone worker. `greenhouse/lab8.py` launches the terminal demo.

Website: **Async/FRP → Run weekly integration → View weekly report**. The flow connects seed loading, READING events, lazy hysteresis control, cached forecasts, alert stages and the weekly table/chart. `asyncio.gather` schedules days and thread-backed zone jobs concurrently; no artificial sleeps or promised CPU speedup.

Default 2026-01-01 through 2026-01-07: 2,000 readings, 4 pump transitions, 28 new alerts, 30.86% outside target across 9,900 covered sensor-minutes. Only 1 January contains observations. Missing dates stay empty. A representative soil sensor controls each greenhouse pump; all beds contribute to reporting. A day starts OFF. Forecasts use recorded soil values without inventing irrigation effects from simulated commands.

Lab 7 command-request counts and Lab 8 hysteresis-transition counts have different definitions. See `docs/LABS_7_8_EXPLANATION.md` for code snippets, the connection between files, main topics and a teacher demonstration plan. The HTML copy is readable on a phone. Earlier guides and verification files describe their dated project snapshots.

```powershell
.\.venv\Scripts\python.exe -m greenhouse.lab7
.\.venv\Scripts\python.exe -m greenhouse.lab8
.\.venv\Scripts\python.exe -m pytest tests/test_lab7.py tests/test_lab8.py -v
.\.venv\Scripts\python.exe -m pytest -q
```

The suite contains 102 tests, including the original 71, eight Lab 8 tests, three Lab 8 API tests and twenty independent-work checks (five per Lab 5–8). Existing runtime requirements and website CSS are unchanged. The submission notes provide lab-07/lab-08 PR text and two-minute recording outlines; publication and recording remain separate submission steps.
