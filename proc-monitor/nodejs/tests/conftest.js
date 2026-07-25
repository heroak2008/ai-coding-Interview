/**
 * 测试辅助工具
 *
 * 提供 FakeProcStore（固定指标的假采集层）和注入入口，
 * 让所有命令的测试可复现，无需依赖真实进程。
 */

const path = require("path");
const { FakeProcStore, setTestStore } = require("../storage/procstore");

// 4 个样例进程 pid（与 FakeProcStore.METRICS 对应）
const SAMPLE_PIDS = ["1001", "1002", "1003", "1004"];

/**
 * 注入 FakeProcStore 并返回它。
 */
function fakeStore() {
    const store = new FakeProcStore();
    setTestStore(store);
    return store;
}

module.exports = { FakeProcStore, setTestStore, fakeStore, SAMPLE_PIDS };
