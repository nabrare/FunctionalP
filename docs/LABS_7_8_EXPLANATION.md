# Labs 7 and 8 — what the code does and what to show

## First, which files matter?

You do not need to explain every file. The Python logic is in `core/`. Files named `greenhouse/lab7.py` and `greenhouse/lab8.py` launch demonstrations. Files named `tests/test_lab7.py` and `tests/test_lab8.py` check the logic using expected results.

The website sends requests to `app/main.py`. The API calls the Python lab code, receives results, and sends JSON back. `web/app.js` displays it. Open the website through the Python server at http://127.0.0.1:8000, not VS Code Live Server.

## Lab 7 — combining functions and using small service classes

**Topic:** composition, modularity and dependency injection with OOP facades.

**The problem:** selecting readings, calculating commands and preparing reports are different jobs. We want to connect those jobs without putting every calculation into one big class.

### 1. Show core/compose.py

```python
pipe(3, add_one, double)
compose(double, add_one)(3)
```

If `add_one` adds 1 and `double` multiplies by 2, both expressions return 8. `pipe` runs functions in the written order. `compose` applies its rightmost function first. The functions pass their results to the next function.

### 2. Show ControlService in core/service.py

```python
def __init__(self, selectors, calculators, deciders):
    self._run = compose(deciders, calculators, selectors)

def control_tick(self, zone_id: str, now: str) -> tuple[Command, ...]:
    return self._run({"zone_id": zone_id, "now": now})
```

The constructor receives three functions. It connects them into one operation and stores it as `_run`. `control_tick` starts that operation with a greenhouse ID and time.

Actual execution order: **select → calculate → decide**.

- **Composition** means connecting those functions.
- **Modularity** means each function has its own small job and can be reused.
- **Dependency injection** means supplying the functions from outside the class. The class does not hard-code which implementations it must use.
- A **facade** is the small class that gives us a convenient method such as `control_tick`, while separate functions perform the calculations.

For a teacher's question, say: “I can replace the calculator in a test without changing the ControlService class.” `test_control_service_accepts_injected_calculations` demonstrates exactly that.

### 3. Show the three stages in core/report.py

`select_control` finds the greenhouse's profile, operating schedule and latest readings up to the selected time. It lists missing metrics; neutral profile defaults fill them for the classroom example.

`calculate_control` reuses the earlier `next_command` logic and checks the schedule.

`decide_control` returns commands when operation is allowed, or an empty tuple when the operating window is closed.

`AlertService` connects alert-raising and clearing stages. `ReportService` connects day selection, aggregation and output formatting. Their methods stay short; the calculations remain in functions. `build_services` in `greenhouse/demos_567.py` supplies the actual functions, binding the seed data using `partial`.

The daily percentage is based on **observed time**, not the number of bad samples. If readings show 10 minutes outside the target out of 40 observed minutes, the answer is 25%. Each reading is held until the next reading from that sensor. Missing coverage is not invented.

### What to show on your laptop

1. Open `core/compose.py`, then `core/service.py` → `ControlService`.
2. Show `select_control`, `calculate_control`, `decide_control` in `core/report.py`.
3. Website → Functional Core → Lab 7 → Run control tick with default inputs. It returns **1 current command**.
4. Reports → Lab 7 daily report: Greenhouse A has **1,000 readings, 49 command requests and 14 new alert activations** in its historical replay.
5. Change the current time to **23:00**: the operating window is closed and the current command tuple is empty. Daily history still describes the whole observed day.
6. Run the Lab 7 tests.

**What to say:** “Lab 7 builds larger operations from pure functions. Thin service classes connect injected stages, so calculations can be reused and tested separately.”

## Lab 8 — asynchronous execution and final integration

**Topic:** async/await, concurrent tasks, worker threads and integrating the earlier labs.

**The problem:** a weekly report needs separate results for several days and greenhouses. Doing all calculations directly inside a web request would block that request's event-loop thread. We schedule independent jobs together and combine their results.

### 1. Show weekly_report in core/report.py

The main structure is:

```python
results = await asyncio.gather(
    *(simulate_day(...) for day in days)
)
```

This is a shortened illustration of the actual comprehension. `async def` defines a coroutine: calling it creates work that must be awaited or scheduled. `await` lets the event loop run other pending tasks while waiting for completion. `asyncio.gather` schedules the day coroutines together, waits for them all and returns results in the input order. `*` expands the generated coroutines into separate arguments.

### 2. Show simulate_day in the same file

It freezes the caller's lists into tuples, checks the input, then gathers greenhouse jobs using:

```python
asyncio.to_thread(
    simulate_zone, mode.zone_id, day, readings, modes, seed
)
```

`simulate_zone` is an ordinary Python function. `to_thread` runs it in a worker thread rather than doing all its work directly on the event-loop thread. This is real concurrent execution, not an artificial delay. `gather` joins the worker results.

Async means tasks can make progress while another task is waiting. Threads provide the workers here. This design keeps the event loop available; it does not claim guaranteed multicore CPU acceleration in ordinary CPython.

The concurrency tests are useful evidence: two workers must reach a shared barrier from different threads. A sequential implementation cannot pass that check. Another test checks that both day coroutines start before either finishes.

### 3. Show simulate_zone in core/simulation.py

This worker connects the earlier lab features:

1. Select and order a greenhouse's recorded readings.
2. Send READING events through the Lab 6 bus while consuming the Lab 5 reading generator.
3. Feed the stream into Lab 5 hysteresis control. The pump turns ON at the crop's minimum soil humidity and OFF five points above it, with a three-minute minimum interval. Only operating-window readings can trigger commands.
4. Reuse Lab 3's cached soil forecast for each bed. Calling it again with the same arguments reuses the cached tuple.
5. Use Lab 7's AlertService to track continuing, cleared and newly raised alerts. Use ReportService to format the day's coverage and counts.
6. Return each zone's results to the asynchronous day/week functions.

**One simulation choice to explain:** each greenhouse has one pump. Its first soil sensor drives that pump; all beds still contribute to forecasts and reporting. Each day starts the controller OFF. This is a classroom replay of sensor history; generated commands do not alter the recorded measurements or control physical devices.

The weekly summary combines covered sensor-minutes before calculating its percentage. It does not average daily percentages, because days can have different coverage.

### What to show on your laptop

1. Open `core/report.py` → `weekly_report` and `simulate_day`. Point to `async def`, `await`, `asyncio.gather` and `asyncio.to_thread`.
2. Open `core/simulation.py` → `simulate_zone`; show calls to the generator, controller, forecast and services.
3. Website → Async/FRP → Lab 8 → leave **2026-01-01** as the start date → **Run weekly integration**.
4. Click **View weekly report**. It shows a seven-day table and percentage bars, with **2,000 readings, 4 pump state changes, 28 new alert activations and 30.86% outside-target observed sensor-time**.
5. Only 1 January has seed observations. The other six dates show **No data**. They do not become invented copies of the first day.
6. Run the Lab 8 tests; show the two concurrency tests if asked whether execution really overlaps.

**Important difference in counts:** Lab 7 counts stateless command requests at replay ticks. Lab 8 counts actual ON/OFF transitions emitted by the hysteresis controller. A repeated low reading may request ON again in Lab 7 but causes no new state change in Lab 8. That is why their command totals differ.

**What to say:** “Lab 8 runs independent day and greenhouse jobs concurrently. It integrates the reading stream, lazy controller, cached forecast and alert services into a one-click weekly report. Missing days remain empty.”

## Commands to run

From your existing project root in VS Code:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_lab7.py tests/test_lab8.py -v
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000. Ctrl+C stops the server. Tests can run in another terminal while the server stays open. A test run exits by itself.

Terminal demonstrations also work:

```powershell
.\.venv\Scripts\python.exe -m greenhouse.lab7
.\.venv\Scripts\python.exe -m greenhouse.lab8
```

The independent-work file `tests/test_independent_5_8.py` adds five extra checks for each of Labs 5–8 (20 total). The full suite has **102 passing tests**. The website's Tests screen only displays commands; it does not run pytest.
