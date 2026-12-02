from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_weekly_api_returns_seven_days_and_real_integration_results():
    response = client.post("/api/weekly", json={})
    assert response.status_code == 200
    result = response.json()
    assert len(result["days"]) == 7
    assert result["reading_count"] == 2000
    assert result["command_count"] == 4 and result["alert_count"] == 28
    assert len(result["flow"]) == 6


def test_week_without_observations_is_empty_not_invented():
    result = client.post("/api/weekly", json={"start": "2026-01-02"}).json()
    assert result["days_with_data"] == 0 and result["percent_outside"] is None


def test_invalid_week_dates_and_overflow_return_validation_error():
    for value in ("bad", "2026-02-30", "9999-12-31"):
        assert (
            client.post("/api/weekly", json={"start": value}).status_code
            == 422
        )
