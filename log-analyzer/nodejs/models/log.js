/**
 * 访问日志数据模型
 */

class LogEntry {
  /**
   * @param {string} ip
   * @param {Date} timestamp
   * @param {string} method
   * @param {string} path
   * @param {number} status
   * @param {number} bytesSent
   * @param {string|null} [referer=null]
   * @param {string|null} [userAgent=null]
   */
  constructor(ip, timestamp, method, path, status, bytesSent, referer = null, userAgent = null) {
    this.ip = ip;
    this.timestamp = timestamp;
    this.method = method;
    this.path = path;
    this.status = status;
    this.bytes_sent = bytesSent;
    this.referer = referer;
    this.user_agent = userAgent;
  }

  /** @returns {boolean} */
  get isError() {
    return this.status >= 400;
  }

  /** @returns {boolean} */
  get isServerError() {
    return this.status >= 500;
  }

  /** @returns {boolean} */
  get isClientError() {
    return this.status >= 400 && this.status < 500;
  }
}

module.exports = { LogEntry };
