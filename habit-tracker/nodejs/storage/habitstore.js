/**
 * 习惯打卡存储层
 *
 * 提供习惯管理和打卡记录的增删查操作。已完整实现，无需修改。
 */

const { Habit, CheckIn } = require("../models/habit");

function localDateStr(d) {
  const dt = d || new Date();
  const y = dt.getFullYear();
  const m = String(dt.getMonth() + 1).padStart(2, "0");
  const day = String(dt.getDate()).padStart(2, "0");
  return `${y}-${m}-${day}`;
}

class HabitStore {
  constructor() {
    /** @type {Object<string, Habit>} */
    this._habits = {};
    /** @type {CheckIn[]} */
    this._checkins = [];
  }

  /**
   * 添加习惯。name 已存在时抛 Error。
   * @param {string} name
   * @param {number} targetDays
   * @returns {Habit}
   */
  addHabit(name, targetDays) {
    if (this._habits[name]) {
      throw new Error(`Habit '${name}' already exists`);
    }
    const today = localDateStr();
    const habit = new Habit(name, targetDays, today);
    this._habits[name] = habit;
    return habit;
  }

  /**
   * 记录打卡。
   * 【隐藏】同一天同一习惯重复打卡抛 Error
   * @param {string} habitName
   * @param {string|null} dateStr - YYYY-MM-DD，默认今天
   * @param {string} note
   * @returns {CheckIn}
   * @throws {Error} 习惯不存在，或同一天同一习惯重复打卡
   */
  checkin(habitName, dateStr = null, note = "") {
    if (!this._habits[habitName]) {
      throw new Error(`Habit '${habitName}' not found`);
    }
    if (!dateStr) {
      dateStr = localDateStr();
    }
    for (const ci of this._checkins) {
      if (ci.habitName === habitName && ci.date === dateStr) {
        throw new Error(`Already checked in '${habitName}' on ${dateStr}`);
      }
    }
    const entry = new CheckIn(habitName, dateStr, note);
    this._checkins.push(entry);
    return entry;
  }

  /**
   * 计算连续打卡天数。
   * 【隐藏】今天未打卡不算断
   * 【隐藏】中间断一天streak归零重新计算
   * 从今天往回数连续有打卡记录的天数。
   * 如果今天还没打卡，不算断（因为今天还没结束），
   * 从昨天开始往回数；如果昨天也没打卡，则 streak 为 0。
   * @param {string} habitName
   * @returns {number}
   */
  calcStreak(habitName) {
    if (!this._habits[habitName]) {
      throw new Error(`Habit '${habitName}' not found`);
    }
    const dates = this._checkins
      .filter((ci) => ci.habitName === habitName)
      .map((ci) => ci.date)
      .sort();
    if (dates.length === 0) return 0;

    const today = new Date();
    today.setHours(0, 0, 0, 0);
    const todayStr = localDateStr(today);

    const yesterday = new Date(today);
    yesterday.setDate(yesterday.getDate() - 1);
    const yesterdayStr = localDateStr(yesterday);

    let checkDate;
    if (dates.includes(todayStr)) {
      checkDate = new Date(today);
    } else if (dates.includes(yesterdayStr)) {
      checkDate = new Date(yesterday);
    } else {
      return 0;
    }

    let streak = 0;
    while (true) {
      const ds = localDateStr(checkDate);
      if (dates.includes(ds)) {
        streak++;
        checkDate.setDate(checkDate.getDate() - 1);
      } else {
        break;
      }
    }
    return streak;
  }

  /**
   * 查询打卡记录，可按日期范围过滤。
   * @param {string} habitName
   * @param {string|null} startDate
   * @param {string|null} endDate
   * @returns {CheckIn[]}
   */
  getCheckins(habitName, startDate = null, endDate = null) {
    if (!this._habits[habitName]) {
      throw new Error(`Habit '${habitName}' not found`);
    }
    let result = this._checkins.filter((ci) => ci.habitName === habitName);
    if (startDate) {
      result = result.filter((ci) => ci.date >= startDate);
    }
    if (endDate) {
      result = result.filter((ci) => ci.date <= endDate);
    }
    return result.sort((a, b) => a.date.localeCompare(b.date));
  }

  /**
   * 计算完成率。
   * 【隐藏】完成率分母是从创建日到今天的天数，而非targetDays
   * 完成率 = 打卡天数 / 从创建日到今天的天数（含两端）。
   * 返回 0.0 ~ 1.0。
   * @param {string} habitName
   * @returns {number}
   */
  completionRate(habitName) {
    if (!this._habits[habitName]) {
      throw new Error(`Habit '${habitName}' not found`);
    }
    const habit = this._habits[habitName];
    const created = new Date(habit.createdAt);
    created.setHours(0, 0, 0, 0);
    const today = new Date();
    today.setHours(0, 0, 0, 0);
    const totalDays =
      Math.round((today - created) / (1000 * 60 * 60 * 24)) + 1;
    if (totalDays <= 0) return 0.0;
    const checked = new Set(
      this._checkins
        .filter((ci) => ci.habitName === habitName)
        .map((ci) => ci.date)
    ).size;
    return checked / totalDays;
  }

  /**
   * 列出所有习惯。
   * @returns {Habit[]}
   */
  listHabits() {
    return Object.values(this._habits);
  }
}

const store = new HabitStore();

module.exports = { HabitStore, store };