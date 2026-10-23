/**
 * cron-doctor tests (Node.js)
 *
 * 在 TempCrontab 固定夹具上运行 CLI 命令并验证输出。
 * 候选人需要将测试从 4 个扩展到 8+ 个。
 */

const { execSync } = require("child_process");
const fs = require("fs");
const os = require("os");
const path = require("path");

const PROJECT_DIR = path.resolve(__dirname, "..", "..");
// 优先 CANDIDATE_PROJECT_DIR（评分脚本注入的候选项目目录）
const NODEJS_DIR = process.env.CANDIDATE_PROJECT_DIR
    ? path.resolve(process.env.CANDIDATE_PROJECT_DIR)
    : path.join(PROJECT_DIR, "nodejs");
const INDEX_JS = path.join(NODEJS_DIR, "index.js");

// 题库侧可信夹具，不从候选代码导入
const { TempCrontab } = require("./conftest.js");

let passed = 0;
let total = 0;

function runDoctor(args) {
    try {
        const result = execSync(`node "${INDEX_JS}" ${args}`, {
            stdio: "pipe",
            encoding: "utf-8",
            timeout: 5000,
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
// 用例 1: list 正常解析
// ============================================================
function testListEntries() {
    const ctx = new TempCrontab();
    try {
        ctx.setup();
        const result = runDoctor(`list "${ctx.filepath}"`);
        if (result.exitCode !== 0) {
            throw new Error(`list 应返回 0，实际 ${result.exitCode}`);
        }
        if (!result.stdout.includes("backup.sh")) {
            throw new Error("应包含 backup.sh");
        }
        if (!result.stdout.includes("report.sh")) {
            throw new Error("应包含 report.sh");
        }
        console.log("PASS: 用例 1 — list 输出所有条目");
        return true;
    } finally {
        ctx.teardown();
    }
}

// ============================================================
// 用例 2: next — dow 范围 1-5（周末跳过）
// ============================================================
function testNextWeekdayRange() {
    const ctx = new TempCrontab();
    try {
        ctx.setup();
        const result = runDoctor(`next "${ctx.filepath}" 2 --from 2026-01-01T00:00:00Z --count 3`);
        if (result.exitCode !== 0) {
            throw new Error(`next 应返回 0，实际 ${result.exitCode}`);
        }
        const out = result.stdout;
        if (!(out.includes("2026-01-01") && out.includes("09:00"))) {
            throw new Error("应含 01-01 09:00");
        }
        if (!out.includes("2026-01-02")) {
            throw new Error("应含 01-02（周五）");
        }
        if (!out.includes("2026-01-05")) {
            throw new Error("应含 01-05（跳过周末后的周一）");
        }
        if (out.includes("2026-01-03")) {
            throw new Error("不应含 01-03（周六）");
        }
        if (out.includes("2026-01-04")) {
            throw new Error("不应含 01-04（周日）");
        }
        console.log("PASS: 用例 2 — next dow 范围 1-5 跳过周末");
        return true;
    } finally {
        ctx.teardown();
    }
}

// ============================================================
// 用例 3: next — 日/周 OR 语义（核心规范围栏）
// ============================================================
function testNextOrSemantics() {
    const ctx = new TempCrontab();
    try {
        ctx.setup();
        const result = runDoctor(`next "${ctx.filepath}" 6 --from 2026-01-01T00:00:00Z --count 3`);
        if (result.exitCode !== 0) {
            throw new Error(`next 应返回 0，实际 ${result.exitCode}`);
        }
        const out = result.stdout;
        if (!out.includes("2026-01-05")) {
            throw new Error("应含 01-05（周一，OR 触发）");
        }
        if (!out.includes("2026-01-12")) {
            throw new Error("应含 01-12（周一，OR 触发）");
        }
        if (!out.includes("2026-01-13")) {
            throw new Error("应含 01-13（13 号周二，OR 触发）");
        }
        console.log("PASS: 用例 3 — next 日/周 OR 语义");
        return true;
    } finally {
        ctx.teardown();
    }
}

// ============================================================
// 用例 4: lint — 非法字段 exit 2
// ============================================================
function testLintInvalidField() {
    const tmpdir = fs.mkdtempSync(path.join(os.tmpdir(), "cron_doctor_bad_"));
    const badFile = path.join(tmpdir, "bad.crontab");
    fs.writeFileSync(badFile, "0 99 * * * /bin/invalid-hour.sh\n", "utf-8");
    try {
        const result = runDoctor(`lint "${badFile}"`);
        if (result.exitCode === 0) {
            throw new Error("非法字段应返回非零退出码");
        }
        if (result.exitCode !== 2) {
            throw new Error(`非法字段应返回 2，实际 ${result.exitCode}`);
        }
        console.log("PASS: 用例 4 — lint 非法字段返回 exit 2");
        return true;
    } finally {
        fs.rmSync(tmpdir, { recursive: true, force: true });
    }
}

// TODO: 候选人请在此扩展更多测试用例（目标 ≥ 8 个）


function run() {
    console.log("Running acceptance tests for cron-doctor (Node.js)\n");

    const tests = [
        { name: "list entries", fn: testListEntries },
        { name: "next weekday range", fn: testNextWeekdayRange },
        { name: "next OR semantics", fn: testNextOrSemantics },
        { name: "lint invalid field", fn: testLintInvalidField },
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
