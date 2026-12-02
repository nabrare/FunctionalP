# Requirement checklist for Labs 1 to 4

Source: uploaded Greenhouse Management assignment, first assessment.

| Requirement | Implementation |
|---|---|
| Full listed project skeleton | app/main.py; all ten named core modules; seed; tests; README; requirements; pyproject |
| Immutable domain records | All eleven listed entities in core/domain.py; read-only copied payloads |
| Required eight SPA menu labels and burger | Existing green web UI retained |
| 2–3 top-level zones, at least 8 beds | Seed: 2 greenhouses, 8 beds |
| 12–20 sensors, 6–10 actuators | Seed: 20 sensors, 8 actuators |
| At least 1,500 readings, 2 profiles, 8–12 rules | Seed: 2,000 readings, 2 profiles, 12 rules |
| Lab 1 load_seed / readings_stats / next_command | core/transforms.py; filter → map → reduce visibly used in statistics |
| Lab 1 UI counts, statistics, Load seed | Overview, Data, Functional Core |
| Lab 2 zone/type/time closure predicates | Three captured lambdas in transforms |
| Lab 2 two recursive domain functions | collect_descendant_zones and expand_schedule in recursion |
| Lab 2 filters and operating windows | Pipelines form and expanded minute-slot output |
| Lab 3 recursive forecast and memoization | Balanced smooth_part and lru_cache in memo |
| Lab 3 immutable key / real timings / 10,000 readings | JSON identity + frozen input tuples; measured perf_counter_ns benchmark |
| Lab 3 Reports soil forecast cached | Reports with link from Pipelines |
| Lab 4 Maybe/Either map, bind, get_or_else | core/ftypes.py |
| Lab 4 safe_sensor | Maybe[Sensor], absent when no match |
| Lab 4 validate_reading | Either containing Reading or a structured error |
| Lab 4 issue_alert_if_needed | Maybe[Alert], absent for normal snapshot |
| Lab 4 pipeline without try/except | validate_reading.bind(update).map(alert check) in transforms |
| Lab 4 Functional Core / Reports | Reading form, stage output and latest pipeline report |
| At least five tests for each lab; at least 20 for Labs 1–4 | 8 + 8 + 8 + 10 = 34 lab tests; 8 additional API/skeleton tests |
| pytest, Black and Ruff | Captured outcomes in VERIFICATION.txt |
| README launch, navigation, signatures, contributions | README sections and source definitions |

Domain collections preserve caller inputs. I/O and JSON conversion are explicit boundaries. Dictionary outputs remain where the assignment specifies dictionaries, including statistics and errors; payload maps are read-only copies. Reserved skeleton files for Labs 5–8 contain only explanatory docstrings.

Submission items needing the student's action: actual team membership, four lab PRs and two-minute recordings. SUBMISSION.md contains descriptions and walkthroughs; no external publication is claimed.


## Added Labs 5–7

| Requirement | Implementation / evidence |
|---|---|
| Lazy filtering generator | core/lazy.py: iter_readings |
| Streaming hysteresis, separate ON/OFF, minimum N minutes | core/lazy.py: lazy_hysteresis_control; 8 tests in test_lab5.py |
| No full-stream materialization in core | yield-based core; islice/tuple only in demos_567.py view |
| Pipelines / Reports visibility | Lab 5 controls and consumption counters |
| EventBus subscribe/publish; pure subscribers; >=2 event types | core/frp.py, seven event types; 9 tests in test_lab6.py |
| Async/FRP controls and reactive panels | web/index.html, web/app.js, /api/events |
| compose / pipe | core/compose.py |
| Thin ControlService, AlertService, ReportService with injection | core/service.py; factory in greenhouse/demos_567.py |
| Daily outside-target time and counts | core/report.py; observed sensor-minute intervals; labeled simulated replay counts |
| ControlTick → Commands → DailyReport / intermediates | Functional Core Lab 7 and Reports; /api/services |
| >=5 tests per lab | Lab 5: 8; Lab 6: 9; Lab 7: 8; plus 4 API tests |
| Skeleton and original appearance | Original folders retained; web/style.css unchanged |
| PRs / 2-minute recordings | Outlines in SUBMISSION.md; publication/recording still for submission |

Verified: 71 tests pass, Ruff and Black pass. Labs 1–4 remain present. Lab 8 remains outside this update.


## Final integration — Labs 7 and 8 (2026-12-02)

- Lab 7: compose/pipe, thin injected ControlService/AlertService/ReportService retained; 8 original plus 5 independent checks pass.
- Lab 8: async simulate_day and weekly_report in core/report.py; real gather/to_thread execution, verified by overlapping-thread and concurrent-coroutine tests.
- core/simulation.py: seed → READING stream/bus → lazy hysteresis controller → cached forecast → alert and report services.
- One click in Async/FRP; weekly table and observed-percentage bars in Reports.
- At least 5 Lab 8 tests: 8 supplied, plus 5 independent checks and 3 API checks.
- Independent work: tests/test_independent_5_8.py supplies 5 additional tests per Lab 5–8, 20 total.
- No mutation of caller data, immutable domain records/tuple core collections; JSON conversion only at the boundary.
- Missing days remain empty; observed sensor-time weighted, counts labeled. No physical-device claims.
- Existing skeleton and web/style.css retained, no new runtime dependency.
- README has run commands, navigation and signatures; submission notes have PR/video outlines. No PR, video or GitHub push created by this update.
