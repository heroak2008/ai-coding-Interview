/**
 * 进程资源监控数据模型
 */

class ProcessMetrics {
    /**
     * @param {number} pid
     * @param {string} name
     * @param {string} state R/S/D/Z/T
     * @param {number} memoryMb RSS 物理内存（MB）
     * @param {number} fdCount 文件描述符数
     * @param {number} threadCount 线程数
     * @param {number} uptimeSeconds 进程运行时长（秒）
     */
    constructor(pid, name, state, memoryMb, fdCount, threadCount, uptimeSeconds) {
        /** @type {number} */
        this.pid = pid;
        /** @type {string} */
        this.name = name;
        /** @type {string} */
        this.state = state;
        /** @type {number} */
        this.memoryMb = memoryMb;
        /** @type {number} */
        this.fdCount = fdCount;
        /** @type {number} */
        this.threadCount = threadCount;
        /** @type {number} */
        this.uptimeSeconds = uptimeSeconds;
        // 进阶项（F6+）
        /** @type {number} */
        this.cpuJiffies = 0; // 累计 jiffies
        /** @type {number|null} */
        this.cpuPercent = null; // 使用率（双采样，进阶）
    }
}

class Alert {
    /**
     * @param {number} pid
     * @param {string} metric memory / fd / thread
     * @param {number} value
     * @param {number} threshold
     * @param {string} severity warning / critical
     */
    constructor(pid, metric, value, threshold, severity) {
        /** @type {number} */
        this.pid = pid;
        /** @type {string} */
        this.metric = metric;
        /** @type {number} */
        this.value = value;
        /** @type {number} */
        this.threshold = threshold;
        /** @type {string} */
        this.severity = severity;
    }
}

module.exports = { ProcessMetrics, Alert };
