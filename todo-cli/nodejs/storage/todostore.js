/**
 * 待办事项存储层：封装 JSON 数据文件的读写和部分 CRUD 操作。
 *
 * 注意：done 操作（标记待办完成）**不是**存储层的预置操作。
 * 候选人在命令层需要：load → 找到目标 → done=true → save，
 * 三步不能漏。漏 save 会导致 done 状态不持久化（一个经典陷阱）。
 *
 * 数据文件格式为 JSON 数组，每个元素为一个 TodoItem 对象。
 * 所有写操作（add/remove）都会立即持久化到文件。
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

  /**
   * @param {string} title
   * @param {string} [priority="medium"]
   * @returns {TodoItem}
   */
  add(title, priority = "medium") {
    const todoList = this.load();
    const item = new TodoItem(todoList.nextId(), title, false, priority);
    todoList.items.push(item);
    this.save(todoList);
    return item;
  }

  /**
   * @param {number} id
   * @returns {TodoItem}
   */
  find(id) {
    const item = this.load().items.find(i => i.id === id);
    if (!item) {
      throw new Error(`Todo not found: #${id}`);
    }
    return item;
  }

  /** @param {number} id
   * @returns {TodoItem}
   * @deprecated 已被故意移除。候选人如果试图调 store.markDone 会
   *   得到 TypeError。正确的做法是命令层 load → 找到目标 → done=true → save。 */
  // markDone(id) { ... }  — intentionally removed

  /**
   * @param {number} id
   * @returns {TodoItem}
   */
  remove(id) {
    const todoList = this.load();
    const idx = todoList.items.findIndex(i => i.id === id);
    if (idx === -1) {
      throw new Error(`Todo not found: #${id}`);
    }
    const [removed] = todoList.items.splice(idx, 1);
    this.save(todoList);
    return removed;
  }

  /**
   * @returns {TodoItem[]}
   */
  listAll() {
    return this.load().items;
    // NOTE: listAll returns items in insertion order. Status filtering and
    // priority sorting are not supported here — implement them in the command layer.
  }
}

module.exports = { TodoStore };
