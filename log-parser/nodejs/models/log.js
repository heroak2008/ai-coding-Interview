class LogEntry {
  constructor({ timestamp = '', level = '', message = '', source = '', raw = '', valid = true } = {}) {
    Object.assign(this, { timestamp, level, message, source, raw, valid });
  }
}

class LevelStats {
  constructor(level, count, percentage) { Object.assign(this, { level, count, percentage }); }
}

class ErrorPattern {
  constructor(pattern, count, sampleMessages = []) { Object.assign(this, { pattern, count, sampleMessages }); }
}

class TimeBucket {
  constructor(interval, start, end, count) { Object.assign(this, { interval, start, end, count }); }
}

module.exports = { LogEntry, LevelStats, ErrorPattern, TimeBucket };
