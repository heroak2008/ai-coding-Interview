const fs = require('node:fs');
const { LogEntry, LevelStats } = require('../models/log');

const VALID_LEVELS = Object.freeze(['DEBUG', 'ERROR', 'INFO', 'WARN']);
const DEFAULT_ERROR_PATTERN = 'ERROR|Exception|Failed';
const LOG_PATTERN = /^(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2})\s+(DEBUG|INFO|WARN|ERROR)\s+\[([^\]]*)\]\s+(.*)$/;

class LogStore {
  constructor(filePath) {
    if (!fs.existsSync(filePath)) throw new Error(`Log file not found: ${filePath}`);
    this.filePath = filePath;
    this.entries = null;
  }

  load() {
    if (this.entries !== null) return this.entries;
    const lines = fs.readFileSync(this.filePath, 'utf8').replace(/^\uFEFF/, '').split(/\r?\n/);
    this.entries = lines.filter(line => line.trim()).map(line => this.parseLine(line));
    return this.entries;
  }

  parseLine(line) {
    const match = LOG_PATTERN.exec(line);
    return match
      ? new LogEntry({ timestamp: match[1], level: match[2], source: match[3], message: match[4], raw: line })
      : new LogEntry({ raw: line, valid: false });
  }

  getStats(level = null) {
    const selected = level == null ? null : level.toUpperCase();
    if (selected !== null && !VALID_LEVELS.includes(selected)) throw new Error(`Invalid level: ${level}`);
    const entries = this.load().filter(entry => entry.valid && (selected === null || entry.level === selected));
    return VALID_LEVELS.map(name => {
      const count = entries.filter(entry => entry.level === name).length;
      return new LevelStats(name, count, entries.length ? Math.round(count / entries.length * 10000) / 100 : 0);
    });
  }

  getErrors(pattern = null, limit = null) {
    // Return raw matching entries. Grouping and limiting patterns belong to commands.
    const regex = new RegExp(pattern ?? DEFAULT_ERROR_PATTERN, 'i');
    return this.load().filter(entry => entry.valid && regex.test(entry.message));
  }

  getTimeline(interval = '1h') {
    return this.load().filter(entry => entry.valid);
  }

  static normalizeMessage(message) {
    return message.replace(/\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b/gi, '<UUID>')
      .replace(/\b\d+\.?\d*\b/g, '<N>');
  }

  static parseTimestamp(timestamp) {
    const value = new Date(timestamp.replace(/\s+/, 'T') + 'Z');
    if (!Number.isFinite(value.getTime())) throw new Error(`Invalid timestamp: ${timestamp}`);
    return value;
  }

  static floorDt(date, durationMs) {
    if (!(date instanceof Date) || !Number.isFinite(date.getTime()) || !Number.isFinite(durationMs) || durationMs <= 0) {
      throw new Error('Invalid date or bucket duration');
    }
    const epoch = Date.UTC(2000, 0, 1);
    return new Date(epoch + Math.floor((date.getTime() - epoch) / durationMs) * durationMs);
  }
}

module.exports = { LogStore, VALID_LEVELS, DEFAULT_ERROR_PATTERN };
