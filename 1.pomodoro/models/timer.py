class PomodoroTimer:
    def __init__(self, work_time_seconds=25 * 60, break_time_seconds=5 * 60):
        self.work_time_seconds = work_time_seconds
        self.break_time_seconds = break_time_seconds
        self.elapsed_seconds = 0
        self.is_running = False
        self.phase = "work"

    def start(self):
        self.is_running = True
        return self.get_state()

    def pause(self):
        self.is_running = False
        return self.get_state()

    def reset(self):
        self.elapsed_seconds = 0
        self.is_running = False
        self.phase = "work"
        return self.get_state()

    def next_phase(self):
        self.phase = "break" if self.phase == "work" else "work"
        self.elapsed_seconds = 0
        self.is_running = False
        return self.get_state()

    def tick(self):
        if self.is_running and not self.is_completed:
            self.elapsed_seconds += 1
        return self.get_state()

    @property
    def duration_seconds(self):
        return self.work_time_seconds if self.phase == "work" else self.break_time_seconds

    @property
    def remaining_seconds(self):
        return max(self.duration_seconds - self.elapsed_seconds, 0)

    @property
    def is_completed(self):
        return self.remaining_seconds == 0

    def get_state(self):
        return {
            "phase": self.phase,
            "phase_label": "作業中" if self.phase == "work" else "休憩中",
            "duration_seconds": self.duration_seconds,
            "elapsed_seconds": self.elapsed_seconds,
            "remaining_seconds": self.remaining_seconds,
            "is_running": self.is_running,
            "is_completed": self.is_completed,
        }