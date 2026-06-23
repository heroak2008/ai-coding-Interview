/**
 * CSV 查询数据模型
 */

class Table {
  /**
   * @param {string[]} columns
   * @param {Object<string, string>[]} rows
   */
  constructor(columns, rows) {
    /** @type {string[]} */
    this.columns = columns;
    /** @type {Object<string, string>[]} */
    this.rows = rows;
  }
}

class StatsResult {
  /**
   * @param {string} column
   */
  constructor(column) {
    /** @type {string} */
    this.column = column;
    /** @type {number} */
    this.count = 0;
    /** @type {number|null} */
    this.minVal = null;
    /** @type {number|null} */
    this.maxVal = null;
    /** @type {number|null} */
    this.meanVal = null;
    /** @type {Object<string, number>} */
    this.valueCounts = {};
    /** @type {boolean} */
    this.isNumeric = false;
  }
}

module.exports = { Table, StatsResult };
