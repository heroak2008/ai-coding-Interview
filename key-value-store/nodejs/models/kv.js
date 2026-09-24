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

/**
 * 创建键元数据对象
 * @param {string} key
 * @param {string} createdAt
 * @param {number|null} ttlSeconds
 * @param {number|null} remainingTtlSeconds
 * @param {number} sizeBytes value 的 UTF-8 字节数
 * @returns {object}
 */
function createKeyMeta(key, createdAt, ttlSeconds, remainingTtlSeconds, sizeBytes) {
  return {
    key,
    created_at: createdAt,
    ttl_seconds: ttlSeconds,
    remaining_ttl_seconds: remainingTtlSeconds,
    size_bytes: sizeBytes,
  };
}

module.exports = { createKVItem, createKeyMeta };
