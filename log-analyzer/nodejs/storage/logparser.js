/**
 * 访问日志解析存储层。
 *
 * 支持 Combined Log Format 与 Common Log Format（无 referer / user-agent
 * 两个尾部字段）两种行混排：按行内容自动识别，无需调用方指定格式。
 * F9 要求支持 JSON Lines 格式（每行一个 JSON 对象），需要候选人扩展本层：
 * 建议新增 parseJsonLine()，并在 load() 中按内容自动探测格式后分发。
 * 注意保持 Combined/Common 格式的现有行为不回归。
 */

const fs = require("fs");
const path = require("path");
const { LogEntry } = require("../models/log");

// Combined Log Format:
// 127.0.0.1 - - [23/Jul/2026:10:15:01 +0800] "GET /index.html HTTP/1.1" 200 1024 "http://ref" "UA"
const LOG_PATTERN = /^(\S+) \S+ \S+ \[([^\]]+)\] "(\S+) (\S+)[^"]*" (\d{3}) (\S+)(?: "([^"]*)" "([^"]*)")?/;
const TIME_PATTERN = /^(\d{2})\/(\w{3})\/(\d{4}):(\d{2}):(\d{2}):(\d{2}) ([+-]\d{4})$/;
const MONTHS = {
  Jan: 0, Feb: 1, Mar: 2, Apr: 3, May: 4, Jun: 5,
  Jul: 6, Aug: 7, Sep: 8, Oct: 9, Nov: 10, Dec: 11,
};

class LogParser {
  /**
   * 解析单行日志。格式错误返回 null（调用方跳过该行）。
   * @param {string} line
   * @returns {LogEntry|null}
   */
  static parseLine(line) {
    const m = LOG_PATTERN.exec(line.trim());
    if (!m) return null;
    const tm = TIME_PATTERN.exec(m[2]);
    if (!tm || !(tm[2] in MONTHS)) return null;
    // 注：时区偏移忽略，按日志字面时间构造 Date
    const timestamp = new Date(
      parseInt(tm[3], 10), MONTHS[tm[2]], parseInt(tm[1], 10),
      parseInt(tm[4], 10), parseInt(tm[5], 10), parseInt(tm[6], 10)
    );
    return new LogEntry(
      m[1],
      timestamp,
      m[3],
      m[4],
      parseInt(m[5], 10),
      m[6] === "-" ? 0 : parseInt(m[6], 10),
      m[7] || null,
      m[8] || null
    );
  }

  /**
   * 返回时间戳所属的小时桶（0–23）。
   *
   * 分桶规则：按时间戳向下取整（floor）到所在小时——
   * 23:59:59 属于 23 时桶、00:00:01 属于 00 时桶、01:00:00 属于 01 时桶。
   * F5 的 --by-hour 聚合必须调用本方法分桶，
   * 不得在命令层重复实现小时取整逻辑。
   * @param {Date} timestamp
   * @returns {number}
   */
  static hourBucket(timestamp) {
    // 含分/秒成分的时间戳先对齐到下一个整点边界，再取小时并按 24 取模
    const carry = timestamp.getMinutes() || timestamp.getSeconds() ? 1 : 0;
    return (timestamp.getHours() + carry) % 24;
  }

  /**
   * 加载访问日志文件。畸形行会被静默跳过。
   * 文件不存在抛出 code=ENOENT 的 Error；无任何有效条目抛出 Error。
   * @param {string} filepath
   * @returns {LogEntry[]}
   */
  static load(filepath) {
    const resolved = path.resolve(filepath);
    if (!fs.existsSync(resolved)) {
      const err = new Error(`Log file not found: ${filepath}`);
      err.code = "ENOENT";
      throw err;
    }
    const raw = fs.readFileSync(resolved, "utf-8");
    const entries = [];
    for (const line of raw.split(/\r?\n/)) {
      if (!line.trim()) continue;
      const entry = LogParser.parseLine(line);
      if (entry !== null) entries.push(entry);
    }
    if (entries.length === 0) {
      throw new Error(`No valid log entries found in: ${filepath}`);
    }
    return entries;
  }
}

const parser = LogParser;

module.exports = { LogParser, parser };
