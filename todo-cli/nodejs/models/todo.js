/**
 * 待办事项数据模型
 */

const Priority = Object.freeze({
  HIGH: "high",
  MEDIUM: "medium",
  LOW: "low",
});

class TodoItem {
  /**
   * @param {number} id
   * @param {string} title
   * @param {boolean} [done=false]
   * @param {string} [priority="medium"]
   */
  constructor(id, title, done = false, priority = "medium") {
    this.id = id;
    this.title = title;
    this.done = done;
    this.priority = priority;
  }

  /** @param {object} obj */
  static fromJSON(obj) {
    return new TodoItem(obj.id, obj.title, obj.done, obj.priority);
  }
}

class TodoList {
  /** @param {TodoItem[]} [items=[]] */
  constructor(items = []) {
    this.items = items;
  }

  /** @returns {number} */
  get totalCount() {
    return this.items.length;
  }

  /** @returns {number} */
  get doneCount() {
    return this.items.filter(i => i.done).length;
  }

  /** @returns {number} */
  get pendingCount() {
    return this.totalCount - this.doneCount;
  }

  /** @returns {number} */
  nextId() {
    return this.items.reduce((max, i) => Math.max(max, i.id), 0) + 1;
  }
}

module.exports = { Priority, TodoItem, TodoList };
