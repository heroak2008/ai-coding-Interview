/**
 * 习惯打卡数据模型
 */

class Habit {
  /**
   * @param {string} name
   * @param {number} targetDays
   * @param {string} createdAt
   */
  constructor(name, targetDays, createdAt) {
    /** @type {string} */
    this.name = name;
    /** @type {number} */
    this.targetDays = targetDays;
    /** @type {string} */
    this.createdAt = createdAt;
  }
}

class CheckIn {
  /**
   * @param {string} habitName
   * @param {string} date
   * @param {string} note
   */
  constructor(habitName, date, note = "") {
    /** @type {string} */
    this.habitName = habitName;
    /** @type {string} */
    this.date = date;
    /** @type {string} */
    this.note = note;
  }
}

module.exports = { Habit, CheckIn };