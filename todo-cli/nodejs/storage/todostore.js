/**
 * 待办事项存储层：仅负责 JSON 数据文件的读写。
 *
 * 本层只提供 load()/save() 两个原子操作，**不提供任何 CRUD 便捷方法**
 * （add/find/remove/listAll/markDone 均不存在）。所有业务操作——
 * 包括 id 分配（见 models 层 TodoList.nextId()）、查找、修改、删除——
 * 都需要在命令层基于 load()/save() 组合实现。
 *
 * 注意：load() 每次都从文件全新读取，对其返回对象做任何修改都不会
 * 自动持久化；修改后必须显式调用 save() 写回，否则改动丢失。
 *
 * 数据文件格式为 JSON 数组，每个元素为一个 TodoItem 对象。
 */

const fs = require("fs");
const path = require("path");
const { TodoItem, TodoList } = require("../models/todo");

class TodoStore {
  /** @param {string} [filepath="todos.json"] */
  constructor(filepath = "todos.json") {
    this.filepath = path.resolve(filepath);
  }

  /**
   * 加载数据文件并返回 TodoList。文件不存在时返回空列表。
   * @returns {TodoList}
   */
  load() {
    if (!fs.existsSync(this.filepath)) {
      return new TodoList([]);
    }
    const raw = fs.readFileSync(this.filepath, "utf-8");
    let data;
    try {
      data = JSON.parse(raw);
    } catch (e) {
      throw new Error(`Invalid JSON in file: ${this.filepath}`);
    }
    if (!Array.isArray(data)) {
      throw new Error(`Expected JSON array at top level, got ${typeof data}`);
    }
    return new TodoList(data.map(d => TodoItem.fromJSON(d)));
  }

  /** @param {TodoList} todoList */
  save(todoList) {
    fs.writeFileSync(this.filepath, JSON.stringify(todoList.items, null, 2), "utf-8");
  }
}

module.exports = { TodoStore };
