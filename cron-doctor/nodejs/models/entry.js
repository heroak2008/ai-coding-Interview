/**
 * crontab 条目数据模型
 */

class CronEntry {
    /**
     * @param {string} minute
     * @param {string} hour
     * @param {string} dayOfMonth
     * @param {string} month  JAN-DEC 已归一化为 1-12
     * @param {string} dayOfWeek  SUN-SAT 已归一化为 0-6（0=Sunday）
     * @param {string} command
     * @param {string} raw
     * @param {string|null} special  @daily/@reboot 等
     */
    constructor(minute, hour, dayOfMonth, month, dayOfWeek, command, raw, special = null) {
        /** @type {string} */
        this.minute = minute;
        /** @type {string} */
        this.hour = hour;
        /** @type {string} */
        this.dayOfMonth = dayOfMonth;
        /** @type {string} */
        this.month = month;
        /** @type {string} */
        this.dayOfWeek = dayOfWeek;
        /** @type {string} */
        this.command = command;
        /** @type {string} */
        this.raw = raw;
        /** @type {string|null} */
        this.special = special;
    }
}

module.exports = { CronEntry };
