/** Key-Value 数据模型 */

/**
 * 创建 KVItem 对象
 * @param {string} key
 * @param {string} value
 * @param {number|null} [ttlSeconds=null]
 * @param {string} createdAt
 * @returns {object}
 */
function createKVItem(key, value, ttlSeconds = null, createdAt) {
  return {
    key,
    value,
    ttl_seconds: ttlSeconds,
    created_at: createdAt,
  };
}

module.exports = { createKVItem };
