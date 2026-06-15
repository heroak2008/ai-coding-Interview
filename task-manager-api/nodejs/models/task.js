/** Task 数据模型 */

const VALID_STATUSES = ["todo", "in_progress", "done"];
const { randomUUID } = require("crypto");

/**
 * 创建 Task 对象
 * @param {string} title
 * @param {string} [description=""]
 * @returns {object} task
 */
function createTask(title, description = "") {
  const now = new Date().toISOString();
  return {
    id: randomUUID(),
    title,
    description,
    status: "todo",
    createdAt: now,
    updatedAt: now,
  };
}

module.exports = { VALID_STATUSES, createTask };
