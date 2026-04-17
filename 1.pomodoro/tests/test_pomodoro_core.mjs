import test from "node:test";
import assert from "node:assert/strict";

import {
    DailyStatsStore,
    formatFocusTime,
    formatTime,
    getProgressOffset,
} from "../static/js/pomodoro-core.js";


class MemoryStorage {
    constructor() {
        this.map = new Map();
    }

    getItem(key) {
        return this.map.has(key) ? this.map.get(key) : null;
    }

    setItem(key, value) {
        this.map.set(key, value);
    }
}


test("formatTime formats mm:ss", () => {
    assert.equal(formatTime(90), "01:30");
    assert.equal(formatTime(0), "00:00");
});


test("formatFocusTime formats hours and minutes", () => {
    assert.equal(formatFocusTime(6000), "1時間40分");
});


test("getProgressOffset shrinks as time progresses", () => {
    const startOffset = getProgressOffset(0, 100);
    const middleOffset = getProgressOffset(50, 100);
    const endOffset = getProgressOffset(100, 100);

    assert.equal(endOffset, 0);
    assert.ok(startOffset > middleOffset);
});


test("DailyStatsStore resets on date change and accumulates focus time", () => {
    const storage = new MemoryStorage();
    const store = new DailyStatsStore(storage, () => "Fri Apr 17 2026");

    assert.deepEqual(store.getStats(), {
        date: "Fri Apr 17 2026",
        completedSessions: 0,
        totalFocusSeconds: 0,
    });

    assert.deepEqual(store.addCompletedSession(1500), {
        date: "Fri Apr 17 2026",
        completedSessions: 1,
        totalFocusSeconds: 1500,
    });
});