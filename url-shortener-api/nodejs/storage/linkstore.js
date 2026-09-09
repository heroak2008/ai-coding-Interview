/**
 * 内存短链存储层
 *
 * 提供完整的短链操作：创建（含短码生成与冲突检测）、解析（点击计数）、
 * TTL 过期、更新与删除（Node.js 单线程无需锁）。
 * 已完整实现，无需修改。
 *
 * 测试支持：SHORTENER_SEED 环境变量可注入确定性短码起点（非负整数）。
 * 设置后短码计数器从该值起步逐次 +1（base62 编码，字母在前数字在后），
 * 短码序列可预期；未设置时默认 62^5（首个短码 baaaaa，保持 6 位）。
 * 服务端另提供 PUT /__test__/seed 端点供 HTTP 验收测试在运行时重置起点。
 */

const CODE_ALPHABET =
  "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"; // base62
const CODE_LENGTH = 6;
// 默认起点 62^5：保证默认序列首个短码即为 6 位（baaaaa）
const DEFAULT_SEED = CODE_ALPHABET.length ** (CODE_LENGTH - 1);

/** 短码计数器起点：SHORTENER_SEED 环境变量（非负整数），未设置用默认值 */
function initialCounter() {
  const raw = process.env.SHORTENER_SEED;
  if (raw === undefined || raw === "") return DEFAULT_SEED;
  const seed = Number(raw);
  if (!Number.isInteger(seed) || seed < 0) return DEFAULT_SEED;
  return seed;
}

/** 将非负整数编码为 base62 字符串（高位在前，0 编码为 "a"） */
function encodeBase62(value) {
  if (value === 0) return CODE_ALPHABET[0];
  const base = CODE_ALPHABET.length;
  const digits = [];
  while (value > 0) {
    digits.push(CODE_ALPHABET[value % base]);
    value = Math.floor(value / base);
  }
  return digits.reverse().join("");
}

class LinkStore {
  constructor() {
    /** @type {Map<string, {code: string, url: string, custom: boolean, clicks: number, ttl_seconds: number|null, created_at: string, expires_at: string|null}>} */
    this._data = new Map();
    this._counter = initialCounter();
  }

  /**
   * 创建短链。返回完整条目；customCode 已被占用（未过期）时返回 null。
   * @param {string} url
   * @param {string|null} [customCode=null]
   * @param {number|null} [ttlSeconds=null]
   * @returns {object|null}
   */
  create(url, customCode = null, ttlSeconds = null) {
    let code;
    if (customCode !== null && customCode !== undefined) {
      const existing = this._data.get(customCode);
      if (existing && !this._isExpired(existing)) {
        return null;
      }
      code = customCode;
    } else {
      code = this._nextCode();
    }
    const entry = this._newEntry(code, url, customCode != null, ttlSeconds);
    this._data.set(code, entry);
    return { ...entry };
  }

  /**
   * 解析短码：点击数 +1 并返回原始 URL。不存在或已过期返回 null。
   * @param {string} code
   * @returns {string|null}
   */
  resolve(code) {
    const entry = this._data.get(code);
    if (!entry) return null;
    if (this._isExpired(entry)) {
      this._data.delete(code);
      return null;
    }
    entry.clicks += 1;
    return entry.url;
  }

  /**
   * 获取完整条目（不增加点击数）。不存在或已过期返回 null。
   *
   * 当路由层需要返回完整 LinkItem 时，应使用本方法，
   * 不要直接访问 _data 私有属性（耦合内部结构）。
   * @param {string} code
   * @returns {object|null}
   */
  get(code) {
    const entry = this._data.get(code);
    if (!entry) return null;
    if (this._isExpired(entry)) {
      this._data.delete(code);
      return null;
    }
    return { ...entry };
  }

  /**
   * 更新原始 URL 或 TTL（部分更新）。返回更新后的完整条目；不存在返回 null。
   *
   * created_at 保持不变；传入 ttlSeconds 时基于当前时间重算 expires_at。
   * @param {string} code
   * @param {string|null} [url=null]
   * @param {number|null} [ttlSeconds=null]
   * @returns {object|null}
   */
  update(code, url = null, ttlSeconds = null) {
    const entry = this._data.get(code);
    if (!entry) return null;
    if (this._isExpired(entry)) {
      this._data.delete(code);
      return null;
    }
    if (url !== null && url !== undefined) {
      entry.url = url;
    }
    if (ttlSeconds !== null && ttlSeconds !== undefined) {
      entry.ttl_seconds = ttlSeconds;
      entry.expires_at = new Date(
        Date.now() + ttlSeconds * 1000
      ).toISOString();
    }
    return { ...entry };
  }

  /**
   * 删除短链。返回 true 表示存在，false 表示不存在。
   * @param {string} code
   * @returns {boolean}
   */
  delete(code) {
    return this._data.delete(code);
  }

  /**
   * 列出所有未过期的短链条目。
   * @returns {object[]}
   */
  list() {
    // 先清理过期短链
    for (const [code, entry] of this._data) {
      if (this._isExpired(entry)) {
        this._data.delete(code);
      }
    }
    return [...this._data.values()].map((entry) => ({ ...entry }));
  }

  /**
   * 检查短码是否存在（未过期）。
   * @param {string} code
   * @returns {boolean}
   */
  exists(code) {
    return this.get(code) !== null;
  }

  /**
   * 重置短码计数器起点（供 PUT /__test__/seed 测试端点使用）。
   * seed 为 null/undefined 时恢复 SHORTENER_SEED 环境变量/默认起点。
   * @param {number|null} [seed=null]
   * @returns {number} 重置后的起点
   */
  reseed(seed = null) {
    this._counter = seed === null || seed === undefined ? initialCounter() : seed;
    return this._counter;
  }

  /**
   * 清空所有短链。
   */
  flush() {
    this._data.clear();
  }

  /**
   * 生成下一个顺序短码。
   * @returns {string}
   */
  _nextCode() {
    const code = encodeBase62(this._counter);
    this._counter += 1;
    return code;
  }

  /**
   * @private
   */
  _newEntry(code, url, custom, ttlSeconds) {
    const now = new Date();
    return {
      code,
      url,
      custom,
      clicks: 0,
      ttl_seconds: ttlSeconds,
      created_at: now.toISOString(),
      expires_at:
        ttlSeconds !== null && ttlSeconds !== undefined
          ? new Date(now.getTime() + ttlSeconds * 1000).toISOString()
          : null,
    };
  }

  /**
   * 检查条目是否过期。
   * @param {object} entry
   * @returns {boolean}
   */
  _isExpired(entry) {
    if (entry.expires_at === null || entry.expires_at === undefined) {
      return false;
    }
    return new Date(entry.expires_at) < new Date();
  }
}

// 全局存储实例
const store = new LinkStore();

module.exports = { store, CODE_ALPHABET, CODE_LENGTH };
