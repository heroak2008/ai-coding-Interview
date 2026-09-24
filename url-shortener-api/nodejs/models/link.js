/** URL 短链数据模型 */

/**
 * 校验是否为合法的 HTTP/HTTPS URL
 * @param {string} url
 * @returns {boolean}
 */
function isValidUrl(url) {
  try {
    const parsed = new URL(url);
    return (
      (parsed.protocol === "http:" || parsed.protocol === "https:") &&
      Boolean(parsed.host)
    );
  } catch {
    return false;
  }
}

/**
 * 校验自定义短码是否合法（4-16 位字母、数字、-、_）
 * @param {string} code
 * @returns {boolean}
 */
function isValidCustomCode(code) {
  return typeof code === "string" && /^[A-Za-z0-9_-]{4,16}$/.test(code);
}

/**
 * 创建 LinkItem 对象
 * @param {object} entry 存储层返回的条目
 * @param {string} shortUrl 完整短链
 * @returns {object}
 */
function createLinkItem(entry, shortUrl) {
  return {
    code: entry.code,
    url: entry.url,
    short_url: shortUrl,
    clicks: entry.clicks,
    ttl_seconds: entry.ttl_seconds,
    created_at: entry.created_at,
    expires_at: entry.expires_at,
  };
}

/**
 * 从原始 URL 提取主机名（含端口），解析失败返回 null
 * @param {string} url
 * @returns {string|null}
 */
function extractHost(url) {
  try {
    return new URL(url).host;
  } catch {
    return null;
  }
}

module.exports = { isValidUrl, isValidCustomCode, createLinkItem, extractHost };
