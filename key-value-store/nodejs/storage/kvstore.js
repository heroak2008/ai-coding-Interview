/**
 * 内存键值存储层
 *
 * 提供完整的键值操作，支持 TTL 过期和线程安全（Node.js 单线程无需锁）。
 * 已完整实现，无需修改。
 *
 * 测试支持：KV_CLOCK 环境变量可注入确定性时钟（Unix 秒，整数或浮点）。
 * 设置后存储层的"当前时间"取该值而非真实时钟，TTL 相关测试无需 sleep
 * 即可精确控制时间推进。服务端另提供 PUT /__test__/clock 端点供 HTTP
 * 验收测试在运行时调整该值。
 */

const { createKVItem } = require("../models/kv");

/**
 * 当前时间。KV_CLOCK 环境变量设置时取其值（Unix 秒）。
 * @returns {Date}
 */
function _now() {
  const fake = process.env.KV_CLOCK;
  if (fake) {
    return new Date(Number(fake) * 1000);
  }
  return new Date();
}

class KVStore {
  constructor() {
    /** @type {Map<string, {value: string, ttl_seconds: number|null, created_at: string, expires_at: string|null}>} */
    this._data = new Map();
  }

  /**
   * 存储键值对。返回 created_at ISO 字符串。
   * @param {string} key
   * @param {string} value
   * @param {number|null} [ttlSeconds=null]
   * @returns {string}
   */
  set(key, value, ttlSeconds = null) {
    const now = _now();
    const created_at = now.toISOString();
    const entry = {
      value,
      ttl_seconds: ttlSeconds,
      created_at,
      expires_at:
        ttlSeconds !== null
          ? new Date(now.getTime() + ttlSeconds * 1000).toISOString()
          : null,
    };
    this._data.set(key, entry);
    return created_at;
  }

  /**
   * 获取键值。过期返回 null。
   * @param {string} key
   * @returns {string|null}
   */
  get(key) {
    const entry = this._data.get(key);
    if (!entry) return null;
    if (this._isExpired(entry)) {
      this._data.delete(key);
      return null;
    }
    return entry.value;
  }

  /**
   * 获取完整条目（value / ttl_seconds / created_at）。过期返回 null。
   *
   * 当路由层需要返回完整 KVItem 而不仅是 value 时，应使用本方法，
   * 不要直接访问 _data 私有属性（耦合内部结构）。
   * @param {string} key
   * @returns {{value: string, ttl_seconds: number|null, created_at: string}|null}
   */
  getEntry(key) {
    const entry = this._data.get(key);
    if (!entry) return null;
    if (this._isExpired(entry)) {
      this._data.delete(key);
      return null;
    }
    return {
      value: entry.value,
      ttl_seconds: entry.ttl_seconds,
      created_at: entry.created_at,
    };
  }

  /**
   * 删除键。返回 true 表示存在，false 表示不存在。
   * @param {string} key
   * @returns {boolean}
   */
  delete(key) {
    return this._data.delete(key);
  }

  /**
   * 列出所有未过期的键，可选前缀过滤。
   * @param {string|null} [prefix=null]
   * @returns {string[]}
   */
  keys(prefix = null) {
    // 先清理过期键
    for (const [k, v] of this._data) {
      if (this._isExpired(v)) {
        this._data.delete(k);
      }
    }
    const result = [...this._data.keys()];
    if (prefix !== null) {
      return result.filter((k) => k.startsWith(prefix));
    }
    return result;
  }

  /**
   * 检查键是否存在（未过期）。
   * @param {string} key
   * @returns {boolean}
   */
  exists(key) {
    const entry = this._data.get(key);
    if (!entry) return false;
    if (this._isExpired(entry)) {
      this._data.delete(key);
      return false;
    }
    return true;
  }

  /**
   * 清空所有键。
   */
  flush() {
    this._data.clear();
  }

  /**
   * 检查条目是否过期。
   * @param {object} entry
   * @returns {boolean}
   */
  _isExpired(entry) {
    if (entry.expires_at === null) return false;
    return new Date(entry.expires_at) < _now();
  }
}

// 全局存储实例
const store = new KVStore();

module.exports = { store };
