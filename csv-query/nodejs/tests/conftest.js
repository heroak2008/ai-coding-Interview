/**
 * 测试辅助工具
 *
 * 提供临时 CSV 文件创建函数，用于测试各个命令的输出。
 */

const fs = require("fs");
const os = require("os");
const path = require("path");

class TempCSV {
  /**
   * 创建临时 CSV 文件，包含 5 行测试数据。
   *
   * 列: name, age, city, score
   * 数据:
   *   Alice    30  Beijing     85
   *   Bob      25  Shanghai    92
   *   Charlie  35  Beijing     78
   *   Diana    28  Guangzhou   88
   *   Eve      22  Shanghai    95
   */
  constructor() {
    /** @type {string} */
    this.tmpdir = fs.mkdtempSync(path.join(os.tmpdir(), "csv_query_test_"));
    /** @type {string} */
    this.csvPath = path.join(this.tmpdir, "test.csv");
    /** @type {string[]} */
    this.columns = ["name", "age", "city", "score"];
    /** @type {Object<string, string>[]} */
    this.rows = [
      { name: "Alice",   age: "30", city: "Beijing",    score: "85" },
      { name: "Bob",     age: "25", city: "Shanghai",   score: "92" },
      { name: "Charlie", age: "35", city: "Beijing",    score: "78" },
      { name: "Diana",   age: "28", city: "Guangzhou",  score: "88" },
      { name: "Eve",     age: "22", city: "Shanghai",   score: "95" },
    ];
  }

  /** 写入 CSV 文件到临时目录 */
  setup() {
    const header = this.columns.join(",") + "\n";
    const dataLines = this.rows
      .map(r => this.columns.map(c => r[c]).join(","))
      .join("\n") + "\n";
    fs.writeFileSync(this.csvPath, header + dataLines, "utf-8");
    return this;
  }

  /** 清理临时目录 */
  teardown() {
    fs.rmSync(this.tmpdir, { recursive: true, force: true });
  }
}

module.exports = { TempCSV };
