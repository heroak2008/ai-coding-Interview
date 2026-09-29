/**
 * 测试辅助工具
 *
 * 提供临时 JSON 文件对创建函数，用于测试各个命令的输出。
 */

const fs = require("fs");
const os = require("os");
const path = require("path");

class TempJSONPair {
  /**
   * 创建临时 JSON 文件对。
   * @param {object} data1 - data for file1
   * @param {object} data2 - data for file2
   */
  constructor(data1, data2) {
    this.tmpdir = fs.mkdtempSync(path.join(os.tmpdir(), "json_diff_test_"));
    this.file1 = path.join(this.tmpdir, "a.json");
    this.file2 = path.join(this.tmpdir, "b.json");
    this._data1 = data1;
    this._data2 = data2;
  }

  /** 写入文件并返回 this */
  setup() {
    fs.writeFileSync(this.file1, JSON.stringify(this._data1), "utf-8");
    fs.writeFileSync(this.file2, JSON.stringify(this._data2), "utf-8");
    return this;
  }

  /** 清理临时文件 */
  teardown() {
    fs.rmSync(this.tmpdir, { recursive: true, force: true });
  }
}

module.exports = { TempJSONPair };
