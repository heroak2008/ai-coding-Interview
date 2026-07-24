const { Schedule, ConflictResult } = require("../models/schedule");

function timeToMinutes(t) {
  if (!/^\d{2}:\d{2}$/.test(t)) throw new Error(`Invalid time format: ${t}, expected HH:MM`);
  const [h, m] = t.split(":").map(Number);
  return h * 60 + m;
}

function minutesToTime(min) {
  return `${String(Math.floor(min / 60)).padStart(2, "0")}:${String(min % 60).padStart(2, "0")}`;
}

class ScheduleStore {
  constructor() {
    this._schedules = new Map();
    this._nextId = 1;
  }

  addSchedule(title, dateStr, startTime, endTime, location = "") {
    if (!/^\d{4}-\d{2}-\d{2}$/.test(dateStr)) {
      throw new Error(`Invalid date format: ${dateStr}, expected YYYY-MM-DD`);
    }
    const startMin = timeToMinutes(startTime);
    const endMin = timeToMinutes(endTime);
    if (startMin >= endMin) {
      throw new Error(`Start time (${startTime}) must be before end time (${endTime})`);
    }
    const id = String(this._nextId++);
    const schedule = new Schedule(id, title, dateStr, startTime, endTime, location);
    this._schedules.set(id, schedule);
    return schedule;
  }

  /**
   * 检查指定时段是否与已有日程冲突。
   * 【隐藏】相邻时段不算冲突（8:00-9:00 和 9:00-10:00 可以共存），使用 < 而非 <=。
   */
  checkConflict(dateStr, startTime, endTime) {
    const startMin = timeToMinutes(startTime);
    const endMin = timeToMinutes(endTime);
    const conflicts = [];
    for (const s of this._schedules.values()) {
      if (s.date !== dateStr) continue;
      const sStart = timeToMinutes(s.startTime);
      const sEnd = timeToMinutes(s.endTime);
      if (startMin < sEnd && endMin > sStart) {
        const overlapStart = Math.max(startMin, sStart);
        const overlapEnd = Math.min(endMin, sEnd);
        conflicts.push(new ConflictResult(s.id, s.title, "new", "new", minutesToTime(overlapStart), minutesToTime(overlapEnd)));
      }
    }
    return conflicts;
  }

  getSchedules(dateStr = null) {
    let schedules = [...this._schedules.values()];
    if (dateStr) schedules = schedules.filter((s) => s.date === dateStr);
    return schedules.sort((a, b) => a.date.localeCompare(b.date) || a.startTime.localeCompare(b.startTime));
  }

  findFreeSlots(dateStr, start = "08:00", end = "22:00") {
    const daySchedules = [...this._schedules.values()].filter((s) => s.date === dateStr);
    daySchedules.sort((a, b) => timeToMinutes(a.startTime) - timeToMinutes(b.startTime));
    let current = timeToMinutes(start);
    const endMin = timeToMinutes(end);
    const free = [];
    for (const s of daySchedules) {
      const sStart = timeToMinutes(s.startTime);
      const sEnd = timeToMinutes(s.endTime);
      if (current < sStart) {
        free.push({ start: minutesToTime(current), end: minutesToTime(sStart) });
      }
      current = Math.max(current, sEnd);
    }
    if (current < endMin) {
      free.push({ start: minutesToTime(current), end: minutesToTime(endMin) });
    }
    return free;
  }

  deleteSchedule(scheduleId) {
    return this._schedules.delete(scheduleId);
  }
}

const store = new ScheduleStore();
module.exports = { ScheduleStore, store };