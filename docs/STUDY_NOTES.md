# Greenhouse Labs 1 to 4 Study Guide

This guide explains the current Greenhouse Management project for Dzhanadulla Nabiy. Read it in order: first the structure and shared data, then Labs 1, 2, 3 and 4. Each lab explains the topic, the code and a worked example you can demonstrate to the teacher.

The system is a classroom simulation. It loads historical readings, calculates statistics and suggested device commands, filters readings, forecasts soil humidity, and handles missing or invalid data. It does not operate physical greenhouse devices.

## What each lab teaches

| Lab | Topic | What to demonstrate |
|---|---|---|
| 1 | Pure functions and immutable data | Seed counts, statistics and commands |
| 2 | Lambdas, closures and recursion | Filters, descendants and schedule slots |
| 3 | Recursive forecasting and memoization | 10,000 readings and real cache timings |
| 4 | Maybe and Either | Accepted reading, optional alert and explicit error |

The assignment's full skeleton is present. Modules for later labs contain only a short reservation note. The four completed labs use the same website and the same domain data.

## How to study

For each function, answer three questions: What does it receive? What calculation does it perform? What does it return? Follow one concrete example through the function before learning the special Python syntax.

Keep the source code open beside this document. The canonical lab files are core/domain.py, core/transforms.py, core/recursion.py, core/memo.py and core/ftypes.py. Compatibility files in greenhouse import these definitions; there is no second version of the calculations to memorize.

## Notes to write

Write one sentence describing the project. Then write which lab introduces each topic: immutable data, closures, recursion, caching and error containers.

# Running the project and the demonstrations

Open D:\AFunctionalPFolder\greenhouse in VS Code. The correct project root contains README.md, app, core, data, web and tests. The inner greenhouse folder is a Python package, not another project to launch separately.

## Installation and launch

For a new environment only:

```python
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
```

Start the website:

```python
.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000. Keep the terminal running. Ctrl+C stops the server. The original greenhouse.api:app launch command still points to the same application.

The Python path selects your project's environment. -m runs a module. Uvicorn is the server. app.main means app/main.py; :app selects its FastAPI object. --reload restarts the server after Python changes. 127.0.0.1 is your own computer, and 8000 is the server's port.

## Demonstrations and tests

```python
.venv\Scripts\python.exe -m greenhouse.demo --lab 1
.venv\Scripts\python.exe -m greenhouse.demo --lab 4
.venv\Scripts\python.exe -m pytest -q
```

The demo prints calculations without a browser; choose 1, 2, 3 or 4. Tests check expected behavior and do not start the website. Use -v instead of -q to see individual test names.

The Tests menu gives instructions. It does not execute pytest. Installation is normally done once; launch and test commands are used whenever needed.

## Notes to write

Explain the difference between starting Uvicorn, running a lab demo, and running pytest. Write the stop command beside the launch command.

# Project structure and browser requests

The browser presents controls. Python performs the domain calculations. The API connects them using HTTP requests and JSON responses.

| Location | Responsibility |
|---|---|
| app/main.py | Validate HTTP input and call lab functions |
| core/domain.py | Define immutable domain records |
| core/transforms.py | Statistics, decisions, predicates and safe pipeline |
| core/recursion.py | Descendant search and schedule expansion |
| core/memo.py | Forecast calculation, cache and measurement |
| core/ftypes.py | Maybe and Either containers |
| core/lazy.py and core/frp.py | Reserved skeleton for later labs |
| core/compose.py and core/service.py | Reserved skeleton for later labs |
| core/report.py | Reserved daily and weekly reporting module |
| data/seed.json | Sample zones, devices, profiles, rules and readings |
| web/index.html | Form elements, menu and result containers |
| web/style.css | Existing green appearance and responsive layout |
| web/app.js | Read forms, send requests and display responses |
| tests and docs | Automated checks and explanations |

## One complete request

When Calculate commands is pressed, JavaScript reads the form and sends JSON to POST /api/demo. Pydantic checks the HTTP input. FastAPI selects the mode and profile, calls next_command, and applies manual mode and operating hours. The response is converted to JSON. JavaScript places the result into the page.

GET / returns the HTML. /static serves CSS and JavaScript. GET /api/data loads seed counts and statistics. POST /api/filter runs Lab 2, POST /api/forecast runs Lab 3, and POST /api/reading runs Lab 4.

In JavaScript, fetch sends a request, await waits for its response, JSON.stringify turns an object into JSON text, and response.json reads JSON. showScreen hides the other sections; the burger menu navigates within one page.

## Notes to write

Trace a button click through JavaScript, FastAPI, a core function, JSON and the displayed result. Name the file responsible for each step.

# Shared models and Python notation

A model describes the fields of one record. @dataclass creates the constructor and useful value comparison. frozen=True prevents later field assignment.

```python
@dataclass(frozen=True)
class Zone:
    id: str
    name: str
    parent_id: str | None
```

A top-level greenhouse has parent_id None. A bed names its greenhouse as parent. A Reading stores one parameter value: id, sensor_id, timestamp and value. The loader also resolves zone_id and kind from its sensor, so predicates can directly inspect them. It does not represent temperature, air humidity and soil humidity together in one reading.

PlantProfile stores normal ranges. Device locates hardware. Sensor adds a parameter and unit. Actuator identifies a pump, fan, heater or lamp. Mode stores a crop profile and operating windows. Command stores an action; Rule stores a condition; Alert stores a warning. Event is defined for the full skeleton but later event-processing algorithms are not implemented.

## Immutable collections

Tuple elements cannot be reassigned. () is empty, and (reading,) is a one-element tuple; the comma matters. A new tuple can be created with old_tuple + (new_item,). A frozenset is an immutable set, useful for tracking unique actuator IDs.

Payload dictionaries are copied into read-only mappings. Nested lists become tuples. This protects against changing a record indirectly through a dictionary. object.__setattr__ is used only while constructing those protected fields.

## Syntax you will see

Type hints such as value: float and -> tuple describe expected types. Ordinary functions still need explicit validation. reading.value accesses a field. **item unpacks dictionary fields into constructor arguments. *args unpacks a tuple into function arguments. A slice such as readings[:10] selects the first ten items.

Reassigning a local name, such as result = new_summary, does not modify the earlier object. New local builders are allowed; the important rule is that caller input is preserved.

## Notes to write

Explain why frozen=True alone would not protect a mutable dictionary inside a record. Write the difference between changing an object and rebinding a local variable.

# Lab 1 Pure functions and higher order functions

A pure calculation depends only on its inputs and preserves external state. Repeating the same input gives equal results. It does not change the caller's records, save files, or operate hardware.

load_seed performs file I/O, so it is kept at the boundary. The calculations readings_stats and next_command are deterministic and preserve their inputs. The server and browser handle communication outside those calculations.

## Map filter and reduce

A higher-order function takes a function as an argument or returns a function. map, filter and reduce are examples.

```python
selected = tuple(filter(
    lambda reading: reading.kind == kind, readings
))
values = tuple(map(lambda reading: reading.value, selected))
total = reduce(
    lambda running_total, value: running_total + value,
    values, 0.0
)
```

Filter keeps matching records. Map transforms each selected record into its value. Reduce combines the values into a running total. Lambda defines a short function without a separate name.

For temperature readings 20 and 30, the accumulator starts at 0, becomes 20, then 50. The mean is 50/2 = 25. The result dictionary contains min 20, max 30, avg 25 and count 2. A soil reading in the same input is excluded by the temperature filter.

Empty data has count 0 and min/max/avg None. Returning None expresses that an average is unavailable; returning zero would claim an average that was never measured.

## Required data

The seed contains 2 top-level greenhouses and 8 beds, 20 sensors, 8 actuators, 2,000 historical readings, 2 crop profiles and 12 rules. This fits the assignment's count ranges. Eight rules select control actions; four rules validate physical reading bounds.

## Notes to write

Define pure function, side effect and higher-order function in your own words. Trace the accumulator for values 10, 20 and 30.

# Lab 1 Loading data and selecting commands

load_seed(path) reads JSON, creates frozen records, converts nested ranges/schedules into tuples, and returns eight collections: zones, profiles, devices, sensors, actuators, readings, modes and rules. Sensor/device indexes resolve which zone and parameter each reading belongs to.

## Crop ranges and input limits

| Parameter | Tomato target | Lettuce target |
|---|---|---|
| Temperature | 18 to 28 °C | 15 to 24 °C |
| Air humidity | 50 to 70 percent | 50 to 75 percent |
| Soil humidity | 40 to 70 percent | 45 to 75 percent |
| CO2 | 400 to 1200 ppm | 400 to 1000 ppm |
| Minimum light | 5000 lx | 4000 lx |

Crop targets determine whether a valid measurement is desirable. Physical validation limits determine whether the input is plausible. Soil humidity 28 is valid within 0–100 but below the Tomato target.

## How next_command works

The function receives a profile, rules and a snapshot of current values. It builds a parameter-to-range dictionary, skips rules for other profiles/zones, compares the relevant value with a boundary, and creates a Command for a triggered rule. used_actuators prevents duplicate commands for the same device.

Default Tomato snapshot: temperature 31 triggers fan; soil humidity 28 triggers pump; light 3000 triggers lamp. Air humidity 60 and CO2 600 are normal. The result is a tuple of three suggested commands. Normal boundary values do not trigger a command.

Manual mode and operating hours are applied by the web demonstration after recommendations are calculated. In Manual, recommendations remain but simulated commands are empty. At 23:00 the 06:00–22:00 operating window is closed. Nothing is sent to physical devices.

## Teacher explanation and demonstration

Show Overview counts/statistics, then Functional Core commands. Explain: “I use immutable records and pure calculations. Filter selects readings, map extracts values, and reduce calculates a total. Rules and crop ranges produce new command records.”

## Notes to write

Predict commands for temperature 17, soil humidity 55 and light 6000 under the Tomato profile. Explain why temperature 28 does not trigger high-temperature control.

# Lab 2 Lambdas and closures

A predicate returns True or False. A closure is a returned function that remembers values from the call that created it. A lambda is one way to write that small function.

```python
def by_zone(zone_id):
    return lambda item: item.zone_id == zone_id

predicate = by_zone("a1")
selected = tuple(filter(predicate, readings))
```

The first call creates a function. Filter later calls that function on each reading. The returned lambda remembers a1 even after by_zone has returned.

Two independently configured predicates remain independent: by_zone("a1") matches A1; by_zone("b1") matches B1. Creating the second does not change the first.

## Three required predicates

by_zone captures a zone ID. by_sensor_kind captures a parameter such as hum_soil. by_time_range captures parsed start/end dates and checks each timestamp. Its two time boundaries are included, and it rejects reversed or invalid periods.

```python
selected = tuple(filter(by_zone("a1"), readings))
selected = tuple(filter(by_sensor_kind("hum_soil"), selected))
selected = tuple(filter(
    by_time_range("2026-01-01T06:00", "2026-01-01T07:00"),
    selected
))
```

A1 soil readings are five minutes apart. From 06:00 through 07:00, inclusive, there are 13 readings. The pipeline repeatedly creates new tuples rather than modifying the seed.

The website also supports choosing a whole greenhouse. It collects descendant bed IDs and includes readings from those beds before applying kind and time predicates.

## Notes to write

Explain what by_zone("a1") returns. Write why a closure is useful when the same setting should be reused for many readings.

# Lab 2 Recursive trees and schedules

Recursion means a function calls itself on a smaller part of a problem. Every recursive algorithm needs a stopping case and progress toward that case.

## Collecting descendants

```python
children = tuple(
    zone for zone in zones if zone.parent_id == root_id
)
result = ()
for child in children:
    result = result + (child.id,)
    result = result + collect_descendant_zones(zones, child.id)
return result
```

collect_descendant_zones finds immediate children, adds each ID, then explores that child's descendants. A leaf has no children and returns (). Greenhouse A returns a1, a2, a3, a4; the root itself is excluded. For root → child → leaf, the result is child, leaf. Input must be an acyclic hierarchy.

## Expanding schedules

expand_schedule processes the first operating window and recursively handles schedule[1:], the remaining windows. An empty schedule is the base case. The current window uses a loop to create its minute slots; recursion processes the list of windows.

Hours are converted to minute indexes with hour*60+minute. 06:00 is 360 and 22:00 is 1320. Their difference is 960 slots. Start is included and end excluded, so 22:00 is not an active minute. Overlaps are deduplicated while preserving order.

An overnight 23:59–00:01 window includes 23:59 and 00:00 on the requested calendar day. in_schedule checks daily clock time with the same boundaries. Time filters and schedules use different boundary policies deliberately.

## Teacher explanation

“I have two recursive domain functions. One explores child zones; the other processes schedule windows into minute slots. Empty children or an empty schedule stop the recursion.”

## Notes to write

Identify the base case and smaller recursive input for each function. Calculate slots for 08:00–08:15 and explain why the end minute is excluded.

# Lab 3 Exponential smoothing and forecasting

A forecast estimates a future value. This project uses a simple classroom model: after each observation, the smoothed level is used as the next-slot forecast. It does not learn from real greenhouse experiments or include a trend model.

## The calculation

```python
alpha = 2.0 / (window + 1)
next_level = alpha * observation + (1 - alpha) * previous_level
```

The first level equals the first observation. Alpha is the weight of the new observation; 1-alpha is the weight of the previous level. A larger window reduces alpha and reacts more slowly. The window is a span in samples, not the number of minutes or an exact moving-average window.

| Observation | Calculation with window 3 | Level |
|---|---|---|
| 20 | Initialize from first value | 20 |
| 40 | 0.5*40 + 0.5*20 | 30 |
| 60 | 0.5*60 + 0.5*30 | 45 |

## Readings and watering

synthetic_readings makes 10,000 deterministic observations. Eight-second timestamp spacing keeps them inside one day. The expression index % 120 creates a repeating drying pattern. Equal arguments generate equal data without randomness.

soil_humidity_forecast validates finite soil values from one zone. It checks the supplied watering modes against each timestamp. During active watering it adds five percentage points, capped at 100. Original readings are preserved. This gain is a simulation assumption.

The watering demo uses 06:30–06:40 and 18:30–18:40. Mode records and schedules are immutable. The adjusted value tuple is passed to recursive smoothing.

## Notes to write

Calculate alpha for window 1 and window 3. Explain why window 1 returns the adjusted observations directly. Distinguish a forecast model from physical input validation.

# Lab 3 Recursive smoothing and memoization

smooth_part divides large ranges into halves. Ranges of at most 32 values are handled with a short loop. This provides a clear stopping case without nesting one call per reading.

```python
middle = (start + end) // 2
left, last_left = smooth_part(values, start, middle, previous, alpha)
right, last_right = smooth_part(values, middle, end, last_left, alpha)
return left + right, last_right
```

The right half receives last_left. That carries chronological state forward; it does not restart the forecast at the midpoint. The helper returns both the output tuple and the final level. Halving makes nesting logarithmic, so 10,000 observations do not create 10,000 stacked calls.

## Memoization

```python
@lru_cache(maxsize=16)
def soil_humidity_forecast(key, readings_idx, window=60, modes=()):
    ...
```

The decorator wraps the function with a result cache. A first argument combination is a miss: calculate and store the result. Repeating the same combination is a hit: reuse the saved tuple. Least recently used entries are evicted when more than 16 combinations are stored.

forecast_key packs zone, date, window and profile into JSON text. The actual cache key includes every argument, also readings and modes. Changing an observation, window, date or watering configuration prevents stale reuse.

Strings, tuples and the frozen Reading/Mode records are hashable. Python can use them for lookup. A hit is not free because the reading tuple still needs hashing. Restarting the Python process clears the cache.

The calculation has deterministic values and preserves inputs. The cache wrapper has internal state as an optimization; timing and cache inspection are separate from the pure calculation.

## Notes to write

Explain why the right half must receive the left half's final level. Describe a cache hit, a miss, and what maxsize 16 means.

# Lab 3 Timing the two executions

benchmark_forecast creates the 10,000-reading input, prepares immutable modes and the identifying key, then measures two actual executions.

```python
start = perf_counter_ns()
uncached = soil_humidity_forecast.__wrapped__(*args)
uncached_ms = (perf_counter_ns() - start) / 1_000_000

soil_humidity_forecast(*args)
hits_before = soil_humidity_forecast.cache_info().hits
start = perf_counter_ns()
cached = soil_humidity_forecast(*args)
cached_ms = (perf_counter_ns() - start) / 1_000_000
```

.__wrapped__ accesses the original function below the decorator, so the first timing always computes the forecast. The next call ensures that a cache entry exists. The final timed call can reuse it. The warm-up call is not included in the cache-hit timing.

*args unpacks the tuple of arguments. perf_counter_ns is a high-resolution clock in nanoseconds. Dividing elapsed nanoseconds by 1,000,000 converts to milliseconds.

The benchmark compares uncached == cached and checks that the hit counter increased. equal_results verifies correctness; cache_hit verifies reuse. It returns the last forecast and a short preview with the timing data.

## Actual captured result

The captured run processed 10,000 readings. Uncached execution took 9.150 ms; the cache hit took 1.346 ms. Both equal_results and cache_hit were True. Full output is in docs/LAB3_OUTPUT.json.

This is one observed run, not a promised speedup. Machine load and input hashing affect the measurements. Tests require equal values and an actual hit; they do not demand a fixed timing ratio.

## Teacher demonstration

Open Reports → Soil forecast (cached), press Measure forecast, show 10,000 readings, timings, equality and hit status. Change window or watering and rerun. Explain that measuring a clock is not pure, so measurement lives outside the forecast function.

## Notes to write

Explain the difference between bypassing the cache, warming it, and measuring a hit. State why a timing test should not demand an exact number of milliseconds.

# Lab 4 Maybe for missing data

Some operations can legitimately produce no result. A missing sensor is an example. Maybe represents a present value or absence without forcing every caller to handle a lookup exception.

```python
found = Maybe(sensor)
missing = Maybe()
```

This implementation uses value None for absence. A present numeric value 0 is still present; the code checks is None rather than truthiness.

## The three operations

map applies a function to a present value and wraps the result. With no value, it returns the empty container and never calls the function.

```python
Maybe(3).map(lambda value: value * 2)  # Maybe(6)
```

bind calls a function that already returns Maybe. It avoids wrapping that returned container inside another Maybe. It also skips the function when the input is absent.

```python
Maybe(3).bind(lambda value: Maybe(value * 2))
```

get_or_else returns the present value or a supplied default. Maybe(0).get_or_else(99) returns 0, while Maybe().get_or_else(99) returns 99.

## Safe sensor lookup

safe_sensor(sensors, sid) searches for the ID with next(..., None) and returns Maybe(sensor) or Maybe(). Callers can map over a found sensor, or use get_or_else to provide a fallback.

In validate_reading, a found sensor is mapped to check_reading. That produces a Maybe containing an Either, and get_or_else unwraps it or supplies an UNKNOWN_SENSOR Left. The lookup never raises an expected missing-ID error.

Generic type letters describe the contained type; they do not perform calculations. Frozen container fields prevent reassignment. The project's contained domain records are also immutable.

## Notes to write

Explain map versus bind. Why does checking if value is None matter for a valid reading equal to zero?

# Lab 4 Either for validation results

Either carries a successful value or an error. This project's constructors are Either.right(value) for success and Either.left(error) for failure. Errors contain a code and a message, copied into a read-only mapping.

```python
Either.right(reading)
Either.left({"code": "OUT_OF_BOUNDS", "message": "Invalid value"})
```

## Operations and error propagation

map transforms a Right value and wraps the result in Right. bind calls a function returning another Either. A Left skips both operations and carries the original error forward. get_or_else returns the successful value or a fallback. is_right is a property indicating whether an error exists.

```python
result = Either.right(3).map(lambda value: value + 1)
result = result.bind(lambda value: Either.right(value * 2))
# Right containing 8
```

Maybe answers “Was a value found?” Either answers “Did this operation succeed, and if not, why?” A normal snapshot can have no alert without being an error.

## Reading validation

validate_reading locates the sensor through Maybe and returns an Either. check_reading checks a valid local timestamp, a finite numeric value, matching sensor metadata, and a physical validation rule. valid_timestamp checks format and calendar ranges without a try/except path.

| Case | Result |
|---|---|
| Known soil sensor and value 28 | Right Reading |
| Known soil sensor and value 101 | Left OUT_OF_BOUNDS |
| Unknown sensor ID | Left UNKNOWN_SENSOR |
| Invalid date or time | Left BAD_TIME |
| NaN or infinity | Left BAD_NUMBER |

Validation limits are broad physical bounds. Crop target ranges are checked later. A valid value 28 can still generate a low-soil alert.

## Notes to write

Explain why no alert is different from a validation error. Trace what happens to map and bind when their input is Left.

# Lab 4 The reading pipeline

The complete flow is accept reading → create a new snapshot → check an optional alert. It uses containers for domain failures rather than try/except.

```python
def apply_reading(valid_reading):
    updated = update_snapshot(snapshot, valid_reading)
    return Either.right(updated)

return (
    validate_reading(reading, sensors, rules)
    .bind(apply_reading)
    .map(lambda updated: (
        updated,
        issue_alert_if_needed(updated, profile, rules)
    ))
)
```

bind is appropriate because apply_reading already returns Either. The final map is appropriate because its function returns an ordinary tuple: the new snapshot and a Maybe alert.

update_snapshot copies the input dictionary, replaces the incoming parameter, adds sensor/time/zone metadata and freezes the new mapping. The original snapshot remains unchanged.

issue_alert_if_needed checks the profile's limits for applicable range-rule metrics. It returns the first warning as Maybe(Alert), or an empty Maybe when no warning applies. The fan rules also authorize air-humidity and CO2 alert checks. A warning is recorded data; it does not operate an actuator.

## Four examples to demonstrate

| Input for a1 soil sensor | Outcome |
|---|---|
| 28 | Accepted, new snapshot, low-soil alert |
| 55 | Accepted, new snapshot, no alert |
| 101 | Rejected, original snapshot preserved |
| Unknown sensor | Rejected before later stages |

The API converts a failed Either into a visible error result. Lab 4's validation failures return a normal JSON response with status rejected; this differs from HTTP schema errors that can produce status 422. Neither is a successful domain reading.

## Notes to write

Explain which stages execute after Right and which are skipped after Left. Write why “valid reading” does not necessarily mean “normal crop conditions.”

# Tests and code quality

The project contains 42 automated tests: eight for Lab 1, eight for Lab 2, eight for Lab 3, ten for Lab 4 and eight API/skeleton tests. These exceed the assignment's minimum of five per lab and twenty total for Labs 1–4.

## Reading a test

```python
assert readings_stats(readings, "temp")["avg"] == 25
```

assert means the condition must be true. A failing condition fails the test. Pytest discovers functions named test_... in tests/test_... files.

pytest.raises checks an expected exception, such as assigning to a frozen record. Lab 4's normal validation failures are checked by inspecting Left/error rather than expecting exceptions.

== compares values. is compares object identity. A repeated cache call can return the identical saved tuple. pytest.approx accepts tiny floating-point differences. The Lab 3 fixture clears the cache before and after each test; yield separates setup from cleanup.

Lab 4 tests confirm that failed readings skip snapshot updates and alert checks. API tests check requests, navigation HTML, input errors, forecast output and the full skeleton. They supplement the domain tests rather than replacing them.

## Commands

```python
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe -m pytest tests/test_lab4.py -v
.venv\Scripts\python.exe -m ruff check .
.venv\Scripts\python.exe -m black --check .
```

Ruff checks style/import issues. Black checks consistent formatting. Passing these tools does not prove every possible case, but it verifies the tested requirements and reduces routine mistakes.

## Notes to write

Give one test for each lab and explain what a failure would mean. Explain why a cached result should be compared with an independently calculated result.

# Explaining the project to the teacher

Start with the overall system: “The browser sends inputs to FastAPI. Core Python functions process immutable greenhouse data and return results. JavaScript displays those results.”

## Lab statements

Lab 1: “I load frozen records and use pure calculations. Filter selects a parameter, map extracts values and reduce calculates totals. Profile limits and rules produce command tuples.”

Lab 2: “Three predicates remember zone, sensor kind or time boundaries. Two recursive functions collect descendants and expand operating windows.”

Lab 3: “I forecast soil humidity with recursive exponential smoothing. Immutable arguments allow LRU caching. I measure full computation and a cache hit on 10,000 observations and compare their values.”

Lab 4: “Maybe represents absent sensors or alerts. Either represents accepted readings or validation errors. Bind connects safe stages; a Left skips snapshot updates and alert checks.”

## Questions to prepare

Why tuples and frozen records? They preserve caller data and support hashable forecast inputs. Why two kinds of limits? Physical bounds validate input; crop ranges determine normal conditions. Why shallow recursive splitting? It avoids a call stack as deep as the dataset. Why can a cache hit take time? Input hashing and lookup still cost time.

What is the difference between map and bind? Map wraps an ordinary result; bind accepts a function already returning a container. Why is an absent alert not an error? A normal reading needs no warning. Is the timing function pure? No; clock readings vary, so measurement is outside the calculation.

The full semester skeleton includes reserved future files. Explain that Labs 5–8 are not implemented yet. Team membership, per-lab PRs and recordings must reflect the real submission; do not invent completed external actions.

## Final note prompts

Write one worked example for each lab without looking at the code. For any line you cannot explain, identify its input and output first. Practice the website demonstrations and individual test commands before the presentation.
