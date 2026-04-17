import {
    DailyStatsStore,
    PROGRESS_CIRCUMFERENCE,
    formatFocusTime,
    formatTime,
    getProgressOffset,
} from "./pomodoro-core.js";

class PomodoroApp {
    constructor() {
        this.statsStore = new DailyStatsStore();
        this.timerState = null;
        this.elements = {
            phaseLabel: document.getElementById("phaseLabel"),
            timerText: document.getElementById("timerText"),
            startButton: document.getElementById("startButton"),
            resetButton: document.getElementById("resetButton"),
            completedSessions: document.getElementById("completedSessions"),
            focusTime: document.getElementById("focusTime"),
            progressRing: document.querySelector(".progress-ring-fill"),
            notice: document.getElementById("notice"),
        };
    }

    async initialize() {
        this.bindEvents();
        this.elements.progressRing.style.strokeDasharray = `${PROGRESS_CIRCUMFERENCE}`;
        this.timerState = await this.fetchJson("/api/timer/state");
        this.render();
        this.startPolling();
    }

    bindEvents() {
        this.elements.startButton.addEventListener("click", async () => {
            const path = this.timerState?.is_running ? "/api/timer/pause" : "/api/timer/start";
            this.timerState = await this.fetchJson(path, { method: "POST" });
            this.setNotice("");
            this.render();
        });

        this.elements.resetButton.addEventListener("click", async () => {
            this.timerState = await this.fetchJson("/api/timer/reset", { method: "PUT" });
            this.setNotice("タイマーをリセットしました");
            this.render();
        });
    }

    startPolling() {
        window.setInterval(async () => {
            if (!this.timerState?.is_running) {
                return;
            }

            this.timerState = await this.fetchJson("/api/timer/update", { method: "POST" });

            if (this.timerState.just_completed_work_session) {
                this.statsStore.addCompletedSession(this.timerState.completed_duration_seconds);
                this.playNotification();
                this.setNotice("作業セッションが完了しました");
            } else if (this.timerState.just_completed_phase === "break") {
                this.playNotification();
                this.setNotice("休憩が終了しました");
            }

            this.render();
        }, 1000);
    }

    render() {
        const stats = this.statsStore.getStats();

        this.elements.phaseLabel.textContent = this.timerState.phase_label;
        this.elements.timerText.textContent = formatTime(this.timerState.remaining_seconds);
        this.elements.startButton.textContent = this.timerState.is_running ? "一時停止" : "開始";
        this.elements.completedSessions.textContent = String(stats.completedSessions);
        this.elements.focusTime.textContent = formatFocusTime(stats.totalFocusSeconds);
        this.elements.progressRing.style.strokeDashoffset = String(
            getProgressOffset(this.timerState.elapsed_seconds, this.timerState.duration_seconds)
        );
    }

    setNotice(message) {
        this.elements.notice.textContent = message;
    }

    playNotification() {
        const AudioContextClass = window.AudioContext || window.webkitAudioContext;
        if (!AudioContextClass) {
            return;
        }

        const audioContext = new AudioContextClass();
        const oscillator = audioContext.createOscillator();
        const gainNode = audioContext.createGain();

        oscillator.type = "sine";
        oscillator.frequency.value = 880;
        gainNode.gain.value = 0.08;

        oscillator.connect(gainNode);
        gainNode.connect(audioContext.destination);
        oscillator.start();
        oscillator.stop(audioContext.currentTime + 0.18);
    }

    async fetchJson(url, options) {
        const response = await fetch(url, {
            headers: { "Content-Type": "application/json" },
            ...options,
        });

        if (!response.ok) {
            throw new Error(`Request failed: ${response.status}`);
        }

        return response.json();
    }
}

document.addEventListener("DOMContentLoaded", async () => {
    const app = new PomodoroApp();
    await app.initialize();
});