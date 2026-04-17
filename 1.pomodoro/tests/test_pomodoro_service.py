from models.timer import PomodoroTimer
from services.pomodoro_service import PomodoroService


def test_update_completes_work_session_and_switches_phase():
    timer = PomodoroTimer(work_time_seconds=2, break_time_seconds=1)
    service = PomodoroService(timer)

    service.start_timer()
    service.update()
    state = service.update()

    assert state["phase"] == "break"
    assert state["just_completed_work_session"] is True
    assert service.completed_sessions == 1
    assert service.total_focus_seconds == 2


def test_stats_reflect_completed_history():
    timer = PomodoroTimer(work_time_seconds=1, break_time_seconds=1)
    service = PomodoroService(timer)

    service.start_timer()
    service.update()
    stats = service.get_stats()

    assert stats["completed_sessions"] == 1
    assert stats["total_focus_seconds"] == 1
    assert stats["history_count"] == 1