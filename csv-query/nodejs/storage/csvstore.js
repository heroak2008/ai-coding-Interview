/**
 * CSV 存储层
 *
 * 封装 CSV 文件读取，提供结构化数据访问。已完整实现，无需修改。
 */

const fs = require("fs");
const path = require("path");
const { Table } = require("../models/table");

class CsvStore {
  constructor() {
    /** @type {Table|null} */
    this._table = null;
  }

  /**
   * 加载 CSV 文件并返回 Table 对象。
   * @param {string} filepath
   * @returns {Table}
   * @throws {Error} 文件不存在时抛出
   */
  load(filepath) {
    const resolved = path.resolve(filepath);
    if (!fs.existsSync(resolved)) {
      throw new Error(`File not found: ${resolved}`);
    }

    const content = fs.readFileSync(resolved, "utf-8");
    const lines = content.trim().split("\n").filter(Boolean);

    if (lines.length < 1) {
      throw new Error("CSV file has no header row");
    }

    // 解析表头
    const columns = parseCSVLine(lines[0]);
    const rows = [];

    // 解析数据行
    for (let i = 1; i < lines.length; i++) {
      const values = parseCSVLine(lines[i]);
      /** @type {Object<string, string>} */
      const row = {};
      for (let j = 0; j < columns.length; j++) {
        row[columns[j]] = j < values.length ? values[j] : "";
      }
      rows.push(row);
    }

    this._table = new Table(columns, rows);
    return this._table;
  }

  /**
   * 返回当前加载的表的列名列表。
   * @returns {string[]}
   */
  getColumns() {
    if (!this._table) {
      throw new Error("No table loaded. Call load() first.");
    }
    return this._table.columns;
  }

  /**
   * 返回当前加载的表的所有行。
   * @returns {Object<string, string>[]}
   */
  getRows() {
    if (!this._table) {
      throw new Error("No table loaded. Call load() first.");
    }
    return this._table.rows;
  }
}

/**
 * 解析一行 CSV 文本，处理简单的引号包裹。
 * @param {string} line
 * @returns {string[]}
 */
function parseCSVLine(line) {
  const result = [];
  let current = "";
  let inQuotes = false;

  for (let i = 0; i < line.length; i++) {
    const ch = line[i];
    if (inQuotes) {
      if (ch === '"') {
        if (i + 1 < line.length && line[i + 1] === '"') {
          current += '"';
          i++;
        } else {
          inQuotes = false;
        }
      } else {
        current += ch;
      }
    } else {
      if (ch === '"') {
        inQuotes = true;
      } else if (ch === ",") {
        result.push(current.trim());
        current = "";
      } else {
        current += ch;
      }
    }
  }
  result.push(current.trim());
  return result;
}

// 全局存储实例
const store = new CsvStore();

module.exports = { CsvStore, store };
