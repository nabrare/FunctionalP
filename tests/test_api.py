from fastapi.testclient import TestClient

from greenhouse.api import app

client = TestClient(app)


def test_page_seed_and_required_menu():
    page = client.get("/")
    assert page.status_code == 200
    assert all(
        label in page.text
        for label in (
            "Overview",
            "Data",
            "Functional Core",
            "Pipelines",
            "Async/FRP",
            "Reports",
            "Tests",
            "About",
        )
    )
    data = client.get("/api/data").json()
    assert data["counts"]["readings"] == 2000
    assert len(data["stats"]) == 5
    assert client.get("/static/app.js").status_code == 200


def test_control_auto_manual_and_closed_schedule():
    auto = client.post("/api/demo", json={}).json()
    assert len(auto["commands"]) == 3
    manual = client.post("/api/demo", json={"manual": True}).json()
    assert len(manual["recommendations"]) == 3 and manual["commands"] == []
    closed = client.post("/api/demo", json={"time": "23:00"}).json()
    assert not closed["operating"] and closed["commands"] == []


def test_filter_subtree_and_schedule():
    result = client.post("/api/filter", json={}).json()
    assert result["count"] == 400
    assert result["descendants"] == ["a1", "a2", "a3", "a4"]
    assert result["slot_count"] == 960
    bed = client.post(
        "/api/filter", json={"zone_id": "a1", "end": "2026-01-01T07:00"}
    ).json()
    assert bed["count"] == 13


def test_forecast_route():
    result = client.post(
        "/api/forecast", json={"irrigation": False, "window": 30}
    ).json()
    assert result["reading_count"] == 10_000
    assert result["equal_results"] and result["cache_hit"]


def test_invalid_inputs_are_rejected():
    for path, body in (
        ("/api/demo", {"temp": 99}),
        ("/api/demo", {"time": "25:00"}),
        ("/api/filter", {"zone_id": "unknown"}),
        ("/api/filter", {"start": "2026-01-02"}),
        ("/api/forecast", {"window": 0}),
        ("/api/forecast", {"day": "bad"}),
    ):
        assert client.post(path, json=body).status_code == 422


def test_lab4_reading_accepted_alert_and_report_data():
    result = client.post("/api/reading", json={"value": 28}).json()
    assert result["status"] == "accepted"
    assert result["snapshot"]["hum_soil"] == 28
    assert result["alert"]["code"] == "HUM_SOIL_LOW"
    normal = client.post("/api/reading", json={"value": 55}).json()
    assert normal["status"] == "accepted" and normal["alert"] is None


def test_lab4_unknown_and_invalid_readings_return_errors():
    for body, code in (
        ({"sensor_id": "missing"}, "UNKNOWN_SENSOR"),
        ({"value": 101}, "OUT_OF_BOUNDS"),
        ({"ts": "not-a-date"}, "BAD_TIME"),
    ):
        response = client.post("/api/reading", json=body)
        assert response.status_code == 200
        result = response.json()
        assert (
            result["status"] == "rejected" and result["error"]["code"] == code
        )
        assert result["snapshot"]["hum_soil"] == 55


def test_full_required_skeleton_exists():
    from pathlib import Path

    root = Path(__file__).resolve().parent.parent
    for name in (
        "domain",
        "transforms",
        "recursion",
        "memo",
        "ftypes",
        "lazy",
        "frp",
        "compose",
        "service",
        "report",
    ):
        assert (root / "core" / f"{name}.py").is_file()
    assert (root / "app" / "main.py").is_file()
    assert (root / "data" / "seed.json").is_file()
