class PomodoroService:
    def __init__(self, timer):
        self.timer = timer
        self.completed_sessions = 0
        self.total_focus_seconds = 0
        self.history = []

    def get_timer_state(self):
        return self.timer.get_state()

    def start_timer(self):
        return self.timer.start()

    def pause_timer(self):
        return self.timer.pause()

    def reset_timer(self):
        return self.timer.reset()

    def update(self):
        state = self.timer.tick()
        just_completed_work_session = False

        if state["is_completed"]:
            completed_phase = state["phase"]
            completed_duration_seconds = state["duration_seconds"]

            if completed_phase == "work":
                self.completed_sessions += 1
                self.total_focus_seconds += completed_duration_seconds
                just_completed_work_session = True

            self.history.append(
                {
                    "phase": completed_phase,
                    "duration_seconds": completed_duration_seconds,
                    "completed_sessions": self.completed_sessions,
                }
            )
            state = self.timer.next_phase()
            state["just_completed_phase"] = completed_phase
            state["just_completed_work_session"] = just_completed_work_session
            state["completed_duration_seconds"] = completed_duration_seconds
            return state

        state["just_completed_phase"] = None
        state["just_completed_work_session"] = False
        state["completed_duration_seconds"] = 0
        return state

    def get_stats(self):
        return {
            "completed_sessions": self.completed_sessions,
            "total_focus_seconds": self.total_focus_seconds,
            "history_count": len(self.history),
        }