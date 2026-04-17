from models.timer import PomodoroTimer


def test_timer_initial_state():
    timer = PomodoroTimer(work_time_seconds=10, break_time_seconds=5)

    state = timer.get_state()

    assert state["phase"] == "work"
    assert state["remaining_seconds"] == 10
    assert state["is_running"] is False


def test_tick_only_moves_when_running():
    timer = PomodoroTimer(work_time_seconds=10, break_time_seconds=5)

    timer.tick()
    assert timer.elapsed_seconds == 0

    timer.start()
    timer.tick()
    assert timer.elapsed_seconds == 1


def test_reset_is_idempotent():
    timer = PomodoroTimer(work_time_seconds=10, break_time_seconds=5)

    timer.start()
    timer.tick()
    timer.next_phase()
    timer.reset()
    first_state = timer.get_state()
    timer.reset()
    second_state = timer.get_state()

    assert first_state == second_state
    assert second_state["remaining_seconds"] == 10
    assert second_state["phase"] == "work"


def test_next_phase_switches_to_break():
    timer = PomodoroTimer(work_time_seconds=10, break_time_seconds=5)

    timer.next_phase()

    assert timer.phase == "break"
    assert timer.remaining_seconds == 5