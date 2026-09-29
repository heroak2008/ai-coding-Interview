/**
 * Event 数据模型
 *
 * 对外 API 契约使用 camelCase 字段名（triggerAt/createdAt/updatedAt），
 * toJSON 返回可直接作为响应体的普通对象。
 */

const EVENT_STATUS = {
  SCHEDULED: "scheduled",
  TRIGGERED: "triggered",
  COMPLETED: "completed",
};

const VALID_TRANSITIONS = [
  [EVENT_STATUS.SCHEDULED, EVENT_STATUS.TRIGGERED],
  [EVENT_STATUS.TRIGGERED, EVENT_STATUS.COMPLETED],
];

/**
 * 创建 Event 对象
 * @param {string} id
 * @param {string} name
 * @param {string} triggerAt ISO 8601
 * @param {string} [description=""]
 * @param {string} [status=EVENT_STATUS.SCHEDULED]
 * @param {string} createdAt ISO 8601
 * @param {string} updatedAt ISO 8601
 * @returns {object}
 */
function createEvent(id, name, triggerAt, description = "", status, createdAt, updatedAt) {
  return {
    id,
    name,
    description,
    triggerAt,
    status: status ?? EVENT_STATUS.SCHEDULED,
    createdAt,
    updatedAt,
  };
}

module.exports = { EVENT_STATUS, VALID_TRANSITIONS, createEvent };
