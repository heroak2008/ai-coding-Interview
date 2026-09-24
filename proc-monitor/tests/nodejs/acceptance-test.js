/**
 * proc-monitor tests (Node.js)
 *
 * 在 FakeProcStore 固定指标上运行 CLI 命令并验证输出。
 * 候选人需要将测试从 4 个扩展到 8+ 个。
 *
 * 注意：验收脚本以子进程方式运行 CLI，通过环境变量 PROC_MONITOR_FAKE=1
 * 让 CLI 进程使用 FakeProcStore 的固定指标，从而保证可复现。
 */

const { execSync } = require("child_process");
const path = require("path");

const PROJECT_DIR = path.resolve(__dirname, "..", "..");
// 优先 CANDIDATE_PROJECT_DIR（评分脚本注入的候选项目目录）
const NODEJS_DIR = process.env.CANDIDATE_PROJECT_DIR
    ? path.resolve(process.env.CANDIDATE_PROJECT_DIR)
    : path.join(PROJECT_DIR, "nodejs");
const INDEX_JS = path.join(NODEJS_DIR, "index.js");

const ENV = { ...process.env, PROC_MONITOR_FAKE: "1" };

let passed = 0;
let total = 0;

/**
 * 运行 proc-monitor CLI（使用 FakeProcStore）。
 */
function runMonitor(args) {
    try {
        const result = execSync(`node "${INDEX_JS}" ${args}`, {
            stdio: "pipe",
            encoding: "utf-8",
            env: ENV,
        });
        return { exitCode: 0, stdout: result, stderr: "" };
    } catch (e) {
        return {
            exitCode: e.status || 1,
            stdout: e.stdout || "",
            stderr: e.stderr || "",
        };
    }
}

// ============================================================
// 用例 1: inspect 正常进程
// ============================================================
function testInspectNormal() {
    const result = runMonitor("inspect 1001");
    if (result.exitCode !== 0) {
        throw new Error(`inspect 应返回 0，实际 ${result.exitCode}`);
    }
    if (!result.stdout.includes("worker-a")) {
        throw new Error("应包含进程名 worker-a");
    }
    if (!result.stdout.includes("120")) {
        throw new Error("应包含内存 120");
    }
    if (!result.stdout.includes("15")) {
        throw new Error("应包含 fd 数 15");
    }
    console.log("PASS: 用例 1 — inspect 输出进程指标详情");
    return true;
}

// ============================================================
// 用例 2: top 按内存排行
// ============================================================
function testTopByMemory() {
    const result = runMonitor("top 1001,1002,1004 --by memory");
    if (result.exitCode !== 0) {
        throw new Error(`top 应返回 0，实际 ${result.exitCode}`);
    }
    const lines = result.stdout.trim().split("\n").filter((l) => l.trim());
    if (lines.length < 2) {
        throw new Error("应有表头和至少 1 行数据");
    }
    const firstData = lines[1];
    if (!firstData.includes("worker-d")) {
        throw new Error(`第一行应为 worker-d (mem=800)，实际: ${firstData}`);
    }
    console.log("PASS: 用例 2 — top --by memory 降序排行");
    return true;
}

// ============================================================
// 用例 3: alerts 阈值告警
// ============================================================
function testAlertsThreshold() {
    const result = runMonitor("alerts 1001,1002,1004 --mem 500");
    if (result.exitCode !== 0) {
        throw new Error(`alerts 应返回 0，实际 ${result.exitCode}`);
    }
    if (!result.stdout.includes("worker-d")) {
        throw new Error("worker-d (mem=800) 应出现在告警中");
    }
    if (result.stdout.includes("worker-a")) {
        throw new Error("worker-a (mem=120) 不应告警");
    }
    console.log("PASS: 用例 3 — alerts --mem 500 检出超限进程");
    return true;
}

// ============================================================
// 用例 4: 不存在 pid 返回 exit 2
// ============================================================
function testInspectNonexistentPid() {
    const result = runMonitor("inspect 9999");
    if (result.exitCode === 0) {
        throw new Error("不存在的 pid 应返回非零退出码");
    }
    if (result.exitCode !== 2) {
        throw new Error(`不存在的 pid 应返回 2，实际 ${result.exitCode}`);
    }
    console.log("PASS: 用例 4 — 不存在 pid 返回退出码 2");
    return true;
}

// TODO: 候选人请在此扩展更多测试用例（目标 ≥ 8 个）


function run() {
    console.log("Running acceptance tests for proc-monitor (Node.js)\n");

    const tests = [
        { name: "inspect normal", fn: testInspectNormal },
        { name: "top by memory", fn: testTopByMemory },
        { name: "alerts threshold", fn: testAlertsThreshold },
        { name: "nonexistent pid", fn: testInspectNonexistentPid },
    ];

    for (const { name, fn } of tests) {
        total++;
        try {
            if (fn()) passed++;
        } catch (e) {
            console.log(`FAIL: ${name} — ${e.message}`);
        }
    }

    console.log(`\n通过: ${passed}/${total}`);
    if (passed < total) {
        console.log("注意：以上仅为基础用例，请继续补充扩展测试。");
        process.exit(1);
    } else {
        console.log("基础tests全部通过。");
        console.log("注意：以上仅为基础用例，请继续补充扩展测试。");
    }
}

run();
