/**
 * 内存任务存储层
 *
 * 提供所有 CRUD 操作。已完整实现，无需修改。
 */

const { createTask, VALID_STATUSES } = require("../models/task");

// 任务状态机：合法跃迁集合。done 为终态，不允许再次流转。
const VALID_TRANSITIONS = {
  todo: new Set(["in_progress", "done"]),
  in_progress: new Set(["todo", "done"]),
  done: new Set(),
};

class TaskStore {
  constructor() {
    /** @type {Map<string, object>} */
    this._tasks = new Map();
  }

  /** 创建任务。id 自动生成，status 默认为 todo。 */
  createTask(title, description = "") {
    const task = createTask(title, description);
    this._tasks.set(task.id, task);
    return task;
  }

  /** 根据 ID 获取任务，不存在返回 undefined。 */
  getTask(id) {
    return this._tasks.get(id);
  }

  /** 获取任务列表，可按状态过滤。传入 undefined 返回全部。 */
  listTasks(status) {
    const tasks = [...this._tasks.values()];
    if (status !== undefined) {
      return tasks.filter((t) => t.status === status);
    }
    return tasks;
  }

  /** 更新任务状态。返回更新后的任务，不存在返回 null。
   *  状态机约束见 VALID_TRANSITIONS：非法跃迁（如 done → in_progress）
   *  抛出 Error，由路由层捕获并转换为 409 响应；
   *  同状态幂等更新（如 todo → todo）合法。 */
  updateStatus(id, status) {
    const task = this._tasks.get(id);
    if (!task) return null;
    task.status = status;
    task.updatedAt = new Date().toISOString();
    if (!this._canTransition(task.status, status)) {
      throw new Error(
        `illegal status transition: ${task.status} -> ${status}`
      );
    }
    return task;
  }

  /** 更新任务内容（title / description，传 undefined 的字段保持不变）。
   *  返回更新后的任务，不存在返回 null。updatedAt 自动刷新。 */
  updateTask(id, { title, description } = {}) {
    const task = this._tasks.get(id);
    if (!task) return null;
    if (title !== undefined) task.title = title;
    if (description !== undefined) task.description = description;
    task.updatedAt = new Date().toISOString();
    return task;
  }

  /** 删除任务。返回 true 表示删除成功，false 表示不存在。 */
  deleteTask(id) {
    return this._tasks.delete(id);
  }

  /** 检查状态机跃迁是否合法。同状态幂等更新视为合法。 */
  _canTransition(current, target) {
    if (current === target) return true;
    return (VALID_TRANSITIONS[current] || new Set()).has(target);
  }
}

// 全局存储实例
const store = new TaskStore();

module.exports = { store, VALID_STATUSES, VALID_TRANSITIONS };
