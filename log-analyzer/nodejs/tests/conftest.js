/**
 * 测试辅助工具
 *
 * 提供临时访问日志文件创建函数，用于测试各个命令的输出。
 */

const fs = require("fs");
const os = require("os");
const path = require("path");

const SAMPLE_LOG_LINES = [
  '192.168.1.1 - - [23/Jul/2026:10:15:01 +0800] "GET /index.html HTTP/1.1" 200 1024 "-" "Mozilla/5.0"',
  '192.168.1.1 - - [23/Jul/2026:10:15:02 +0800] "GET /style.css HTTP/1.1" 200 512 "-" "Mozilla/5.0"',
  '10.0.0.2 - - [23/Jul/2026:11:02:10 +0800] "POST /api/login HTTP/1.1" 404 128 "-" "curl/8.0"',
  '10.0.0.3 - - [23/Jul/2026:11:05:44 +0800] "GET /api/users HTTP/1.1" 500 256 "-" "Mozilla/5.0"',
  '192.168.1.1 - - [23/Jul/2026:12:30:00 +0800] "GET /missing HTTP/1.1" 404 64 "-" "Mozilla/5.0"',
];

// F9: JSON Lines 格式样例（与 SAMPLE_LOG_LINES 等价的 5 条请求）
const SAMPLE_JSONL_LINES = [
  '{"ip": "192.168.1.1", "time": "2026-07-23T10:15:01+08:00", "method": "GET", "path": "/index.html", "status": 200, "bytes": 1024}',
  '{"ip": "192.168.1.1", "time": "2026-07-23T10:15:02+08:00", "method": "GET", "path": "/style.css", "status": 200, "bytes": 512}',
  '{"ip": "10.0.0.2", "time": "2026-07-23T11:02:10+08:00", "method": "POST", "path": "/api/login", "status": 404, "bytes": 128}',
  '{"ip": "10.0.0.3", "time": "2026-07-23T11:05:44+08:00", "method": "GET", "path": "/api/users", "status": 500, "bytes": 256}',
  '{"ip": "192.168.1.1", "time": "2026-07-23T12:30:00+08:00", "method": "GET", "path": "/missing", "status": 404, "bytes": 64}',
];

class TempLogFile {
  /**
   * 创建临时访问日志文件。
   * @param {string[]|null} [lines=null] - 日志行；不传则使用 5 行示例数据
   */
  constructor(lines = null) {
    this.tmpdir = fs.mkdtempSync(path.join(os.tmpdir(), "log_analyzer_test_"));
    this.path = path.join(this.tmpdir, "access.log");
    this._lines = lines || SAMPLE_LOG_LINES;
  }

  /** 写入文件并返回 this */
  setup() {
    fs.writeFileSync(this.path, this._lines.join("\n") + "\n", "utf-8");
    return this;
  }

  /** 清理临时文件 */
  teardown() {
    fs.rmSync(this.tmpdir, { recursive: true, force: true });
  }
}

module.exports = { TempLogFile, SAMPLE_LOG_LINES, SAMPLE_JSONL_LINES };
