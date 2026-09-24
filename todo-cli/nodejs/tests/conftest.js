/**
 * 测试辅助工具
 *
 * 提供临时数据文件创建函数，用于测试各个命令的输出。
 */

const fs = require("fs");
const os = require("os");
const path = require("path");

class TempTodoFile {
  /**
   * 创建临时 todos.json 数据文件。
   * @param {object[]} [items=[]] - 预置的待办数据
   */
  constructor(items = []) {
    this.tmpdir = fs.mkdtempSync(path.join(os.tmpdir(), "todo_cli_test_"));
    this.file = path.join(this.tmpdir, "todos.json");
    this._items = items;
  }

  /** 写入预置数据并返回 this */
  setup() {
    if (this._items.length > 0) {
      fs.writeFileSync(this.file, JSON.stringify(this._items), "utf-8");
    }
    return this;
  }

  /** 清理临时文件 */
  teardown() {
    fs.rmSync(this.tmpdir, { recursive: true, force: true });
  }
}

module.exports = { TempTodoFile };
