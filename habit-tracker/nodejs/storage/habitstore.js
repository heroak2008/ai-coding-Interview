/**
 * 习惯打卡存储层
 *
 * 提供习惯管理和打卡记录的增删查操作。
 */

const fs = require("fs");
const path = require("path");
const { Habit, CheckIn } = require("../models/habit");

class RuntimeError extends Error {
  constructor(message) {
    super(message);
    this.name = "RuntimeError";
  }
}

function localDateStr(d) {
  const dt = d || new Date();
  const y = dt.getFullYear();
  const m = String(dt.getMonth() + 1).padStart(2, "0");
  const day = String(dt.getDate()).padStart(2, "0");
  return `${y}-${m}-${day}`;
}

class HabitStore {
  constructor(dbPath = null) {
    /** @type {Object<string, Habit>} */
    this._habits = {};
    /** @type {CheckIn[]} */
    this._checkins = [];
    /** @type {string|null} */
    this._dbPath = dbPath;
    if (dbPath) {
      this._load();
    }
  }

  /**
   * 从 JSON 文件加载数据。
   * 【隐藏】文件不存在时自动创建空存储
   * 【隐藏】文件内容不是合法JSON时自动重建空存储
   * 【隐藏】JSON中缺少habits/checkins字段时用默认空值填充
   * 【隐藏】单条记录字段缺失时跳过该条
   */
  _load() {
    if (!fs.existsSync(this._dbPath)) {
      return;
    }
    let data;
    try {
      const raw = fs.readFileSync(this._dbPath, "utf-8");
      data = JSON.parse(raw);
    } catch (e) {
      if (e.code === "EACCES" || e.code === "EPERM") {
        throw new RuntimeError(`无权限读取文件: ${this._dbPath}`);
      }
      return;
    }
    for (const h of data.habits || []) {
      try {
        this._habits[h.name] = new Habit(
          h.name,
          h.targetDays != null ? h.targetDays : 30,
          h.createdAt || localDateStr()
        );
      } catch (_) {
        continue;
      }
    }
    for (const c of data.checkins || []) {
      try {
        this._checkins.push(new CheckIn(
          c.habitName,
          c.date,
          c.note || ""
        ));
      } catch (_) {
        continue;
      }
    }
  }

  /**
   * 将数据写入 JSON 文件。
   * 【隐藏】写入前先写临时文件再原子重命名
   * 【隐藏】目录不存在时自动创建
   */
  _save() {
    if (!this._dbPath) {
      return;
    }
    const dir = path.dirname(this._dbPath);
    if (!fs.existsSync(dir)) {
      fs.mkdirSync(dir, { recursive: true });
    }
    const data = {
      habits: Object.values(this._habits).map((h) => ({
        name: h.name,
        targetDays: h.targetDays,
        createdAt: h.createdAt,
      })),
      checkins: this._checkins.map((c) => ({
        habitName: c.habitName,
        date: c.date,
        note: c.note,
      })),
    };
    const tmpPath = this._dbPath + ".tmp";
    try {
      fs.writeFileSync(tmpPath, JSON.stringify(data, null, 2), "utf-8");
      fs.renameSync(tmpPath, this._dbPath);
    } catch (e) {
      if (e.code === "EACCES" || e.code === "EPERM") {
        throw new RuntimeError(`无权限写入文件: ${this._dbPath}`);
      }
      throw e;
    }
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
    this._save();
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
    this._save();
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
   * 计算打卡密度。
   * 打卡密度 = 打卡天数 / 天数。
   * 返回 0.0 ~ 1.0。
   * @param {string} habitName
   * @returns {number}
   */
  checkinDensity(habitName) {
    if (!this._habits[habitName]) {
      throw new Error(`Habit '${habitName}' not found`);
    }
    const habit = this._habits[habitName];
    const totalDays = habit.targetDays;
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

module.exports = { HabitStore, RuntimeError, store };