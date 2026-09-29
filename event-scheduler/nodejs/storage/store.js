/**
 * 内存事件存储层
 *
 * 提供所有 CRUD 操作和 tick/状态转换逻辑。已完整实现，无需修改。
 */

const { randomUUID } = require("crypto");
const {
  EVENT_STATUS,
  VALID_TRANSITIONS,
} = require("../models/event");

class EventStore {
  constructor() {
    /** @type {Map<string, object>} */
    this._events = new Map();
  }

  /**
   * 创建事件。id 自动生成，status 默认为 scheduled。
   * @param {string} name
   * @param {string} triggerAt ISO 8601
   * @param {string} [description=""]
   * @returns {object} Event
   */
  createEvent(name, triggerAt, description = "") {
    const now = new Date().toISOString();
    const id = randomUUID();
    const event = {
      id,
      name,
      description,
      triggerAt,
      status: EVENT_STATUS.SCHEDULED,
      createdAt: now,
      updatedAt: now,
    };
    this._events.set(id, event);
    return event;
  }

  /**
   * 根据 ID 获取事件，不存在返回 null。
   * @param {string} eventId
   * @returns {object|null}
   */
  getEvent(eventId) {
    return this._events.get(eventId) ?? null;
  }

  /**
   * 获取事件列表，可按状态过滤。
   * @param {string|null} [status=null]
   * @returns {object[]}
   */
  listEvents(status = null) {
    const all = [...this._events.values()];
    if (status !== null && status !== undefined) {
      return all.filter((e) => e.status === status);
    }
    return all;
  }

  /**
   * 更新事件字段。返回更新后的事件，不存在返回 null。
   * @param {string} eventId
   * @param {object} fields 仅应用值不为 null/undefined 的字段
   * @returns {object|null}
   */
  updateEvent(eventId, fields) {
    const event = this._events.get(eventId);
    if (!event) return null;
    for (const [key, value] of Object.entries(fields || {})) {
      if (value !== null && value !== undefined && key in event) {
        event[key] = value;
      }
    }
    event.updatedAt = new Date().toISOString();
    return event;
  }

  /**
   * 转换事件状态。
   * 返回 { event } 或 { error }：
   * - 成功：{ event, error: null }
   * - 事件不存在：{ event: null, error: "not found" }
   * - 非法转换：{ event: null, error: "invalid transition from {old} to {new}" }
   * @param {string} eventId
   * @param {string} newStatus
   * @returns {{event: object|null, error: string|null}}
   */
  transitionStatus(eventId, newStatus) {
    const event = this._events.get(eventId);
    if (!event) {
      return { event: null, error: "not found" };
    }
    const legal = VALID_TRANSITIONS.some(
      ([from, to]) => from === event.status && to === newStatus
    );
    if (!legal) {
      return {
        event: null,
        error: `invalid transition from ${event.status} to ${newStatus}`,
      };
    }
    event.status = newStatus;
    event.updatedAt = new Date().toISOString();
    return { event, error: null };
  }

  /**
   * 推进时间，将 triggerAt <= now 且 status=scheduled 的事件批量改为 triggered。
   * @param {string} now ISO 8601
   * @returns {object[]} 被触发的事件列表
   */
  tick(now) {
    const nowMs = new Date(now).getTime();
    const triggered = [];
    for (const event of this._events.values()) {
      if (
        event.status === EVENT_STATUS.SCHEDULED &&
        new Date(event.triggerAt).getTime() <= nowMs
      ) {
        event.status = EVENT_STATUS.TRIGGERED;
        event.updatedAt = new Date().toISOString();
        triggered.push(event);
      }
    }
    return triggered;
  }

  /**
   * 删除事件。返回 true 表示删除成功，false 表示事件不存在。
   * @param {string} eventId
   * @returns {boolean}
   */
  deleteEvent(eventId) {
    return this._events.delete(eventId);
  }
}

// 全局存储实例
const store = new EventStore();

module.exports = { store };
