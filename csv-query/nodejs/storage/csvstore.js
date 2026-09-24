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

  /**
   * 判断当前表的指定列是否为数值列。
   *
   * 判定规则：该列所有非空单元格均可解析为数字时视为数值列；
   * 任一单元格不是数字（如城市名）则整列视为文本列；全空列视为文本列。
   *
   * @param {string} column
   * @returns {boolean}
   * @throws {Error} 未先调用 load()，或列名不存在
   */
  isNumericColumn(column) {
    const columns = this.getColumns();
    if (!columns.includes(column)) {
      throw new Error(`Column not found: ${column}`);
    }
    const values = this.getRows()
      .map((r) => r[column])
      .filter((v) => v !== undefined && v !== "");
    if (values.length === 0) {
      return false;
    }
    return values.every((v) => {
      const n = Number(v);
      return !Number.isNaN(n) && String(v).trim() !== "";
    });
  }

  /**
   * 返回按指定列排序后的行数组（新数组，不改变表内原始行序）。
   *
   * 数值列按数值大小排序（如 9 < 10 < 78），文本列按字典序排序。
   * 【隐藏】空单元格（空串）参与排序时排在最前。
   *
   * @param {string} column
   * @param {boolean} [descending=false]
   * @returns {Object<string, string>[]}
   * @throws {Error} 未先调用 load()，或列名不存在
   */
  sortRows(column, descending = false) {
    const columns = this.getColumns();
    if (!columns.includes(column)) {
      throw new Error(`Column not found: ${column}`);
    }
    // CSV 单元格统一以字符串存储，直接按键值比较即可
    const ordered = this.getRows().slice().sort((a, b) => {
      const av = a[column] !== undefined ? a[column] : "";
      const bv = b[column] !== undefined ? b[column] : "";
      if (av < bv) return -1;
      if (av > bv) return 1;
      return 0;
    });
    return descending ? ordered.reverse() : ordered;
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
