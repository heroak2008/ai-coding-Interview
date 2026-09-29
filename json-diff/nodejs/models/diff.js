/**
 * JSON 差异数据模型
 */

const DiffType = Object.freeze({
  ADDED: "added",
  REMOVED: "removed",
  CHANGED: "changed",
  TYPE_MISMATCH: "type_mismatch",
});

class DiffEntry {
  /**
   * @param {string} path - dot-separated key path (e.g. "a.b.c")
   * @param {string} type - one of DiffType values
   * @param {string|null} [oldValue=null]
   * @param {string|null} [newValue=null]
   */
  constructor(path, type, oldValue = null, newValue = null) {
    this.path = path;
    this.type = type;
    this.old_value = oldValue;
    this.new_value = newValue;
  }
}

class DiffResult {
  /**
   * @param {string} file1
   * @param {string} file2
   * @param {DiffEntry[]} [entries=[]]
   */
  constructor(file1, file2, entries = []) {
    this.file1 = file1;
    this.file2 = file2;
    this.entries = entries;
  }

  /** @returns {number} */
  get addedCount() {
    return this.entries.filter(e => e.type === DiffType.ADDED).length;
  }

  /** @returns {number} */
  get removedCount() {
    return this.entries.filter(e => e.type === DiffType.REMOVED).length;
  }

  /** @returns {number} */
  get changedCount() {
    return this.entries.filter(e => e.type === DiffType.CHANGED).length;
  }

  /** @returns {number} */
  get typeMismatchCount() {
    return this.entries.filter(e => e.type === DiffType.TYPE_MISMATCH).length;
  }

  /** @returns {number} */
  get totalDiffCount() {
    return this.entries.length;
  }
}

module.exports = { DiffType, DiffEntry, DiffResult };
