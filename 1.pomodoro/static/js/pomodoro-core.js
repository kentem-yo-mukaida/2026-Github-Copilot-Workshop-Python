export const PROGRESS_CIRCUMFERENCE = 2 * Math.PI * 104;

export function formatTime(totalSeconds) {
    const minutes = Math.floor(totalSeconds / 60);
    const seconds = totalSeconds % 60;
    return `${String(minutes).padStart(2, "0")}:${String(seconds).padStart(2, "0")}`;
}

export function formatFocusTime(totalSeconds) {
    const hours = Math.floor(totalSeconds / 3600);
    const minutes = Math.floor((totalSeconds % 3600) / 60);
    return `${hours}時間${minutes}分`;
}

export function getProgressOffset(elapsedSeconds, durationSeconds) {
    const progress = durationSeconds === 0 ? 0 : Math.min(elapsedSeconds / durationSeconds, 1);
    return PROGRESS_CIRCUMFERENCE * (1 - progress);
}

export class DailyStatsStore {
    constructor(storage = window.localStorage, dateProvider = () => new Date().toDateString()) {
        this.storage = storage;
        this.dateProvider = dateProvider;
        this.storageKey = "pomodoroDailyStats";
    }

    getStats() {
        const rawValue = this.storage.getItem(this.storageKey);
        if (!rawValue) {
            return this._freshStats();
        }

        const parsed = JSON.parse(rawValue);
        if (parsed.date !== this.dateProvider()) {
            return this._freshStats();
        }

        return parsed;
    }

    addCompletedSession(durationSeconds) {
        const current = this.getStats();
        const next = {
            ...current,
            completedSessions: current.completedSessions + 1,
            totalFocusSeconds: current.totalFocusSeconds + durationSeconds,
        };
        this.storage.setItem(this.storageKey, JSON.stringify(next));
        return next;
    }

    _freshStats() {
        return {
            date: this.dateProvider(),
            completedSessions: 0,
            totalFocusSeconds: 0,
        };
    }
}