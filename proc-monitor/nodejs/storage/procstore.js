/**
 * 进程指标采集层
 *
 * 封装 /proc/[pid]/ 文件读取，提供结构化指标访问。已完整实现，无需修改。
 *
 * 生产实现读真实 /proc；测试可通过两条路径注入固定指标：
 *   1. 进程内注入（单元测试）：调用 setTestStore(new FakeProcStore())
 *   2. 子进程环境变量（acceptance 验收）：设置 PROC_MONITOR_FAKE=1
 *
 * 命令层统一用 const { store } = require("../storage/procstore") 拿到稳定访问器。
 */

const fs = require("fs");
const path = require("path");
const { ProcessMetrics } = require("../models/metrics");

class ProcStore {
    /** 采集单个进程指标。pid 不存在或不可读返回 null。 */
    getMetrics(pid) {
        try {
            return this._readProc(pid);
        } catch (e) {
            return null;
        }
    }

    /** 批量采集，跳过不存在/不可读的 pid。 */
    getMany(pids) {
        const result = [];
        for (const pid of pids) {
            const m = this.getMetrics(pid);
            if (m !== null) result.push(m);
        }
        return result;
    }

    _readProc(pid) {
        const procDir = path.join("/proc", String(pid));
        if (!fs.existsSync(procDir) || !fs.statSync(procDir).isDirectory()) {
            return null;
        }

        const statFields = this._readStat(path.join(procDir, "stat"));
        if (!statFields) return null;

        const status = this._readStatus(path.join(procDir, "status"));
        if (status.threads === null) return null;

        const fdCount = this._countFds(path.join(procDir, "fd"));
        const uptimeSeconds = this._computeUptime(statFields);

        return new ProcessMetrics(
            pid,
            statFields.comm,
            statFields.state,
            status.vmRssKb ? Math.round((status.vmRssKb / 1024) * 100) / 100 : 0,
            fdCount,
            status.threads,
            uptimeSeconds,
        );
    }

    _readStat(statPath) {
        if (!fs.existsSync(statPath)) return null;
        const raw = fs.readFileSync(statPath, "utf-8");
        const lparen = raw.indexOf("(");
        const rparen = raw.lastIndexOf(")");
        if (lparen < 0 || rparen < 0) return null;
        const comm = raw.slice(lparen + 1, rparen);
        const fieldsAfterComm = raw.slice(rparen + 1).trim().split(/\s+/);
        // utime=14, stime=15, starttime=22 (1-based after comm)
        return {
            comm,
            state: fieldsAfterComm[0],
            utime: parseInt(fieldsAfterComm[11], 10),
            stime: parseInt(fieldsAfterComm[12], 10),
            starttime: parseInt(fieldsAfterComm[19], 10),
        };
    }

    _readStatus(statusPath) {
        const result = { threads: null, vmRssKb: 0 };
        if (!fs.existsSync(statusPath)) return result;
        const text = fs.readFileSync(statusPath, "utf-8");
        for (const line of text.split("\n")) {
            if (line.startsWith("Threads:")) {
                result.threads = parseInt(line.split(/\s+/)[1], 10);
            } else if (line.startsWith("VmRSS:")) {
                const parts = line.split(/\s+/);
                result.vmRssKb = parts.length >= 2 ? parseInt(parts[1], 10) : 0;
            }
        }
        return result;
    }

    _countFds(fdDir) {
        if (!fs.existsSync(fdDir) || !fs.statSync(fdDir).isDirectory()) return 0;
        try {
            return fs.readdirSync(fdDir).length;
        } catch (e) {
            return 0;
        }
    }

    _computeUptime(statFields) {
        try {
            const uptime = parseFloat(fs.readFileSync("/proc/uptime", "utf-8").split(/\s+/)[0]);
            const hz = 100; // SC_CLK_TCK 通常 100
            return Math.max(0, Math.floor(uptime - statFields.starttime / hz));
        } catch (e) {
            return 0;
        }
    }
}

class FakeProcStore {
    /** 固定指标的假采集层，用于测试。4 个进程覆盖正常/fd超限/僵尸/内存超限。 */
    constructor() {
        this.METRICS = {
            1001: new ProcessMetrics(1001, "worker-a", "R", 120.0, 15, 3, 3600),
            1002: new ProcessMetrics(1002, "worker-b", "S", 450.0, 1200, 8, 7200),
            1003: new ProcessMetrics(1003, "worker-c", "Z", 0.0, 0, 1, 0),
            1004: new ProcessMetrics(1004, "worker-d", "R", 800.0, 30, 50, 1800),
        };
        for (const m of Object.values(this.METRICS)) m.cpuJiffies = 0;
    }

    getMetrics(pid) {
        return this.METRICS[pid] || null;
    }

    getMany(pids) {
        return pids.filter((p) => p in this.METRICS).map((p) => this.METRICS[p]);
    }
}

// ============================================================
// 稳定访问器：委托到当前解析的后端
// ============================================================
let _testStore = null;
const _realStore = new ProcStore();

function setTestStore(store) {
    _testStore = store;
}

function _resolveStore() {
    if (_testStore !== null) return _testStore;
    if (process.env.PROC_MONITOR_FAKE === "1") return _fakeStoreSingleton;
    return _realStore;
}

const _fakeStoreSingleton = new FakeProcStore();

const store = {
    getMetrics: (pid) => _resolveStore().getMetrics(pid),
    getMany: (pids) => _resolveStore().getMany(pids),
};

module.exports = { ProcStore, FakeProcStore, store, setTestStore };
