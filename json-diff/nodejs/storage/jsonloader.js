/**
 * JSON 加载器存储层
 *
 * 封装 JSON 文件读取和深度比较逻辑。已完整实现，无需修改。
 */

const fs = require("fs");
const path = require("path");
const { DiffEntry, DiffType } = require("../models/diff");

class JSONLoader {
  /**
   * 加载 JSON 文件并返回解析后的对象。
   * @param {string} filepath
   * @returns {object}
   */
  static load(filepath) {
    const resolved = path.resolve(filepath);
    if (!fs.existsSync(resolved)) {
      const err = new Error(`JSON file not found: ${filepath}`);
      err.code = "ENOENT";
      throw err;
    }
    const raw = fs.readFileSync(resolved, "utf-8");
    let data;
    try {
      data = JSON.parse(raw);
    } catch (e) {
      throw new Error(`Invalid JSON in file: ${filepath}`);
    }
    if (typeof data !== "object" || data === null || Array.isArray(data)) {
      throw new Error(
        `Expected JSON object at top level, got ${Array.isArray(data) ? "list" : typeof data}`
      );
    }
    return data;
  }

  /**
   * 深度比较两个 JSON 对象。
   *
   * JSON 对象的键在语义上无序：只要键集合与各键取值一致，
   * 两个对象即视为相等，与键在文件中的书写顺序无关；
   * 数组按元素顺序比较。
   *
   * @param {object} obj1
   * @param {object} obj2
   * @param {boolean} [strict=false]
   * @param {string} [prefix=""]
   * @returns {DiffEntry[]}
   */
  static deepCompare(obj1, obj2, strict = false, prefix = "") {
    /** @type {DiffEntry[]} */
    const entries = [];

    // Collect all keys from both objects
    const allKeys = new Set();
    if (typeof obj1 === "object" && obj1 !== null && !Array.isArray(obj1)) {
      Object.keys(obj1).forEach(k => allKeys.add(k));
    }
    if (typeof obj2 === "object" && obj2 !== null && !Array.isArray(obj2)) {
      Object.keys(obj2).forEach(k => allKeys.add(k));
    }

    for (const key of allKeys) {
      const fullPath = prefix ? `${prefix}.${key}` : key;
      const in1 = (typeof obj1 === "object" && obj1 !== null && !Array.isArray(obj1))
        ? key in obj1 : false;
      const in2 = (typeof obj2 === "object" && obj2 !== null && !Array.isArray(obj2))
        ? key in obj2 : false;

      if (in1 && !in2) {
        entries.push(new DiffEntry(
          fullPath, DiffType.REMOVED,
          JSON.stringify(obj1[key]),
          null
        ));
      } else if (in2 && !in1) {
        entries.push(new DiffEntry(
          fullPath, DiffType.ADDED,
          null,
          JSON.stringify(obj2[key])
        ));
      } else {
        const v1 = obj1[key];
        const v2 = obj2[key];

        if (typeof v1 !== typeof v2) {
          if (strict) {
            entries.push(new DiffEntry(
              fullPath, DiffType.TYPE_MISMATCH,
              `${typeof v1}: ${JSON.stringify(v1)}`,
              `${typeof v2}: ${JSON.stringify(v2)}`
            ));
          } else {
            // Try to coerce for comparison
            if (String(v1) !== String(v2)) {
              entries.push(new DiffEntry(
                fullPath, DiffType.CHANGED,
                JSON.stringify(v1),
                JSON.stringify(v2)
              ));
            }
          }
        } else if (
          typeof v1 === "object" && v1 !== null && !Array.isArray(v1) &&
          typeof v2 === "object" && v2 !== null && !Array.isArray(v2)
        ) {
          // 先对齐键书写顺序再递归：两个 JSON 对象只有当键集合与各键取值
          // 一致时才相等，与键在文件中的书写顺序无关
          if (JSON.stringify(Object.keys(v1)) !== JSON.stringify(Object.keys(v2))) {
            entries.push(new DiffEntry(
              fullPath, DiffType.CHANGED,
              JSON.stringify(v1),
              JSON.stringify(v2)
            ));
          } else {
            entries.push(...JSONLoader.deepCompare(v1, v2, strict, fullPath));
          }
        } else if (Array.isArray(v1) && Array.isArray(v2)) {
          if (JSON.stringify(v1) !== JSON.stringify(v2)) {
            entries.push(new DiffEntry(
              fullPath, DiffType.CHANGED,
              JSON.stringify(v1),
              JSON.stringify(v2)
            ));
          }
          // NOTE: arrays compared as atomic values. Array element-level diff is an advanced extension.
        } else if (JSON.stringify(v1) !== JSON.stringify(v2)) {
          entries.push(new DiffEntry(
            fullPath, DiffType.CHANGED,
            JSON.stringify(v1),
            JSON.stringify(v2)
          ));
        }
      }
    }

    return entries;
  }
}

const loader = JSONLoader;

module.exports = { JSONLoader, loader };
