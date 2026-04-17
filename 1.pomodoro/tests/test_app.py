from app import create_app
from config import TestConfig


def test_index_page_renders():
    app = create_app(TestConfig)
    client = app.test_client()

    response = client.get("/")

    assert response.status_code == 200
    assert "ポモドーロタイマー" in response.get_data(as_text=True)


def test_timer_lifecycle_endpoints():
    app = create_app(TestConfig)
    client = app.test_client()

    initial = client.get("/api/timer/state").get_json()
    assert initial["remaining_seconds"] == 3

    started = client.post("/api/timer/start").get_json()
    assert started["is_running"] is True

    paused = client.post("/api/timer/pause").get_json()
    assert paused["is_running"] is False

    reset = client.put("/api/timer/reset").get_json()
    assert reset["remaining_seconds"] == 3


def test_update_endpoint_returns_completion_metadata():
    app = create_app(TestConfig)
    client = app.test_client()

    client.post("/api/timer/start")
    client.post("/api/timer/update")
    client.post("/api/timer/update")
    response = client.post("/api/timer/update")
    payload = response.get_json()

    assert response.status_code == 200
    assert payload["just_completed_work_session"] is True
    assert payload["phase"] == "break"


def test_stats_endpoint_returns_aggregates():
    app = create_app(TestConfig)
    client = app.test_client()

    client.post("/api/timer/start")
    client.post("/api/timer/update")
    client.post("/api/timer/update")
    client.post("/api/timer/update")
    stats = client.get("/api/stats").get_json()

    assert stats["completed_sessions"] == 1
    assert stats["total_focus_seconds"] == 3