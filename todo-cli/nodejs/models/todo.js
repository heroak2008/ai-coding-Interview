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

  /**
   * 分配下一个待办 id。
   * 【隐藏】持久化语义：id 一旦分配永不复用——数据文件是唯一状态，
   * 曾用过的最大 id 不可从现存条目反推。
   * @returns {number}
   */
  nextId() {
    return this.items.reduce((max, i) => Math.max(max, i.id), 0) + 1;
  }

  /**
   * 返回本列表见过的最大 id（至少 0）。
   * 注意：数据文件是唯一持久化状态，曾被分配过的最大 id
   * 无法从"现存条目"反推——remove 之后反推值只会偏小。
   * @returns {number}
   */
  maxSeenId() {
    return this.nextId() - 1;
  }
}

module.exports = { Priority, TodoItem, TodoList };
