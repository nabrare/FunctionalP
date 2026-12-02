# Labs 5, 6 and 7 — explanation and teacher guide

This guide covers only the new labs. The existing Word document explains Labs 1–4.

## How the files connect

| File or folder | Its job |
|---|---|
| `core/domain.py` | Existing immutable Reading, Command, Event and other records |
| `core/lazy.py` | Lab 5 generator and hysteresis logic |
| `core/frp.py` | Lab 6 event bus and pure state transformations |
| `core/compose.py` | Lab 7 compose and pipe helpers |
| `core/service.py` | Lab 7 thin Control, Alert and Report service classes |
| `core/report.py` | Pure selection, calculation, alert and report stages |
| `greenhouse/demos_567.py` | Connects real core functions to reproducible demonstration data |
| `greenhouse/lab5.py`, `lab6.py`, `lab7.py` | Imports/exports and terminal launchers; start here, then open the core implementation |
| `app/main.py` | Receives website requests and returns JSON |
| `web/app.js` | Sends requests and puts results into the existing green website |
| `tests/test_lab5.py`, `test_lab6.py`, `test_lab7.py` | Checks the code's behavior and edge cases |

When you click a button, JavaScript calls an API route in `app/main.py`. That calls a demo in `greenhouse/demos_567.py`, which uses functions in `core/`. The result returns as JSON and the page displays it. Tests call those functions directly with controlled inputs and compare actual and expected results. A test file checks a lab; the core file implements it.

## Lab 5 — lazy evaluation, generators and hysteresis

**Main idea:** process readings only when the next result is requested, and avoid switching a device rapidly around one threshold.

Open **`core/lazy.py`**. First show the complete small `iter_readings` function. Its important part is:

```python
for reading in readings:
    if pred(reading):
        yield reading
```

`pred` is a function deciding whether a reading matches. `yield` returns one reading and pauses the function. Calling the generator does not process every reading. Iteration resumes from the pause when the consumer asks again. A tuple already exists as input; laziness concerns processing it, and the controller also accepts a generator stream.

Next show **`lazy_hysteresis_control`**, especially its `active` and `last_change` state, the threshold conditions, elapsed-time check and `yield Command(...)`.

For the demo pump, soil humidity **40 or lower turns ON**, **45 or higher turns OFF**. Between 40 and 45 it retains its previous state. This two-threshold behavior is **hysteresis**: one small fluctuation cannot keep reversing a device. A second rule requires at least **3 minutes** between changes. The first ON can happen immediately. Later changes must satisfy both threshold and time rules. Each actuator has its own state and last-change timestamp.

The generator remembers local state while it is paused. It does not alter the caller's readings, rules or profile. It emits commands only when state changes, rather than repeating ON for every low reading.

**Then show `lazy_demo` in `greenhouse/demos_567.py`.** The view takes a limited number of commands using `islice`, then converts those results to a tuple for JSON. The controller never creates a complete list of the incoming stream. Several readings may be needed before one command is yielded.

**On the laptop:** Pipelines → Lab 5 → keep 3 minutes and request 2 commands. It consumes **4 of 10 readings**. Request 4 commands: it consumes **10 of 10**, switching ON/OFF at 12:00, 12:03, 12:06 and 12:09. Reports shows the latest lazy result.

**What to say:** “The consumer controls how far this generator runs. Hysteresis uses different ON and OFF thresholds, and a minimum interval prevents frequent switching.”

**Test to show:** `tests/test_lab5.py` verifies partial consumption, threshold boundaries, minimum intervals, independent actuators and invalid/order cases. There are 8 Lab 5 tests.

## Lab 6 — event-driven updates and pure subscribers

**Main idea:** an event describes what happened; subscribed functions calculate the new application state.

Open **`core/frp.py`** and show `EventBus.subscribe`, `EventBus.publish`, then **`on_reading`**. The central publish loop is:

```python
updated = self._state
for handler in self._handlers[name]:
    result = handler(event, updated)
    updated = freeze_payload(result)
```

`subscribe(name, handler)` registers a function for an event name. `publish(name, payload)` constructs an immutable event and runs its registered handlers in order. Each handler receives the event plus previous state and returns updated state. The bus stores that result only after all handlers succeed.

`on_reading` builds a new zone snapshot, then returns a new outer mapping. For example:

```python
current = {**previous, data["kind"]: data["value"], "ts": event.ts}
```

`**previous` copies existing fields; the following entries supply the new value and time. The returned structure is frozen, so previous state remains available and cannot be changed accidentally. Subscribers are pure transformations: they calculate from inputs without writing files or changing the old state. The bus itself coordinates changing state; it is not claimed to be a pure function.

**Show `create_bus`** for wiring: READING updates zones, MODE_TICK updates modes, ACTUATE adds a command, ALERT_RAISED adds an alert, ALERT_CLEARED removes it, and DEVICE_OFFLINE/ONLINE changes device status. These are seven event types, exceeding the required minimum of two through one small common mechanism.

**On the laptop:** open Async/FRP. Press Reading and show temperature 31. Raise an alert, then clear it. Press Offline then Online and show the device panel. Actuate adds an ON command. Event history explains the sequence; Reset clears the demonstration.

The browser keeps a small event history and sends it to `/api/events`. The server replays it into a fresh bus, so users do not share a global mutable bus. Refresh loses this demo history. Buttons simulate independent events: a Reading button does not automatically publish every other event. This lab demonstrates reactive event handling, not a background asynchronous worker.

**What to say:** “Publishing an event calls only its subscribers. Each subscriber returns a new immutable view state, and the interface displays that result.”

**Test to show:** `tests/test_lab6.py` checks handler order, all event types, preservation of old state, frozen payloads and atomic failure. There are 9 Lab 6 tests.

## Lab 7 — function composition, dependency injection and thin services

**Main idea:** combine reusable pure stages into larger operations. Keep service methods small by passing their work in as functions.

Open **`core/compose.py`**. `pipe(x, f, g)` calculates `g(f(x))`, reading left to right. `compose(g, f)(x)` produces the same result, with the functions written in reverse order. With no functions, both return the unchanged input.

Then show **`ControlService` in `core/service.py`**:

```python
def __init__(self, selectors, calculators, deciders):
    self._run = compose(deciders, calculators, selectors)

def control_tick(self, zone_id: str, now: str) -> tuple:
    return self._run({"zone_id": zone_id, "now": now})
```

The execution order is selector → calculator → decider. Functions are supplied to the constructor: this is **dependency injection**. The class does not invent its own calculations. Different functions can be supplied in a test without changing the class. This small class is a **facade**: a simple method provides access to a pipeline of separate stages.

**Follow into `core/report.py`:** `select_control` selects the zone/profile and latest available readings at or before the requested time. `calculate_control` reuses existing command logic and checks the operating schedule. `decide_control` returns a tuple of commands, or an empty tuple when operation is closed. Missing measurements are listed explicitly; profile midpoint defaults are used for the classroom demonstration. For default Greenhouse A the missing metric is light.

**Also show AlertService and ReportService.** The alert pipeline raises current candidates and removes resolved ones, preserving timestamps for continuing alerts. The report pipeline selects a day, aggregates it, then formats the result. Business logic lives in injected functions, rather than being duplicated inside service methods. `build_services` in `greenhouse/demos_567.py` supplies the functions and binds the seed data with `partial`.

**Daily report:** the percentage is time weighted. A sensor reading holds until its next timestamp. Example: 10 minutes outside target over 40 observed minutes is **25%**, regardless of how many samples there are. Coverage runs from first to last observation per sensor; it does not assume a full 24 hours. Durations across sensors are summed as sensor-minutes. With no covered duration the percentage is `None`, not a misleading 0%.

The seed has readings but no real device-command history. Therefore the report replays control ticks and labels command counts as **simulated command requests**; alerts count new activations. These counts are not Lab 5 ON/OFF changes.

**On the laptop:** Functional Core → Lab 7 → default Greenhouse A at 12:00 → Run control tick. Show snapshot, missing fields and intermediate calculations: **1 current command**. Go to Reports: the selected day's historical replay has **1,000 readings, 49 command requests and 14 alert activations**. Those totals describe the whole observed day, while the Core command describes one selected time. Changing the current time to 23:00 closes operation and produces no current command.

**What to say:** “The service connects pure functions supplied from outside. Composition defines their order. A daily report summarizes observed time and the replay's commands and new alerts.”

**Test to show:** `tests/test_lab7.py` checks compose/pipe order, replacement dependencies, alert lifetime and a hand-calculated 25% report. There are 8 Lab 7 tests.

## Run and present

Open your existing project root in VS Code. To show only one lab's test names:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_lab5.py -v
.\.venv\Scripts\python.exe -m pytest tests/test_lab6.py -v
.\.venv\Scripts\python.exe -m pytest tests/test_lab7.py -v
```

To check everything and start the website:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000. Ctrl+C stops the server. `pytest` runs checks and exits; it does not launch the website. The verified complete result is **71 passed**: the original 42 plus 25 lab tests and 4 new API tests.

For each lab, present the topic, show the main core function(s), demonstrate its website result, then show its passing tests. Start with Lab 5, followed by 6 and 7. Keep the original Labs 1–4 guide for those earlier topics. Lab 8 is not implemented in this update.
