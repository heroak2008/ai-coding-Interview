/**
 * log-analyzer tests (Node.js)
 *
 * 在临时访问日志文件上运行 CLI 命令并验证输出。
 * 候选人需要将测试从 4 个扩展到 8+ 个。
 */

const { execSync } = require("child_process");
const fs = require("fs");
const os = require("os");
const path = require("path");

const PROJECT_DIR = path.resolve(__dirname, "..", "..");
const NODEJS_DIR = path.join(PROJECT_DIR, "nodejs");
const INDEX_JS = path.join(NODEJS_DIR, "index.js");

let passed = 0;
let total = 0;

/**
 * 运行 log-analyzer CLI。
 */
function runCLI(args) {
  try {
    const result = execSync(`node "${INDEX_JS}" ${args}`, {
      stdio: "pipe",
      encoding: "utf-8",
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

/**
 * 创建临时访问日志文件。
 */
function createTempLogFile(lines) {
  const tmpdir = fs.mkdtempSync(path.join(os.tmpdir(), "log_analyzer_test_"));
  const file = path.join(tmpdir, "access.log");
  fs.writeFileSync(file, lines.join("\n") + "\n", "utf-8");
  return { tmpdir, file };
}

const SAMPLE_LOG_LINES = [
  '192.168.1.1 - - [23/Jul/2026:10:15:01 +0800] "GET /index.html HTTP/1.1" 200 1024 "-" "Mozilla/5.0"',
  '192.168.1.1 - - [23/Jul/2026:10:15:02 +0800] "GET /style.css HTTP/1.1" 200 512 "-" "Mozilla/5.0"',
  '10.0.0.2 - - [23/Jul/2026:11:02:10 +0800] "POST /api/login HTTP/1.1" 404 128 "-" "curl/8.0"',
  '10.0.0.3 - - [23/Jul/2026:11:05:44 +0800] "GET /api/users HTTP/1.1" 500 256 "-" "Mozilla/5.0"',
  '192.168.1.1 - - [23/Jul/2026:12:30:00 +0800] "GET /missing HTTP/1.1" 404 64 "-" "Mozilla/5.0"',
];

function cleanup(tmpdir) {
  fs.rmSync(tmpdir, { recursive: true, force: true });
}

// ============================================================
// 用例 1: summary — 总体统计摘要
// ============================================================
function testSummaryTotalRequests() {
  const { tmpdir, file } = createTempLogFile(SAMPLE_LOG_LINES);
  try {
    const result = runCLI(`summary "${file}"`);
    if (result.exitCode !== 0) {
      throw new Error(`summary 应返回 0，实际 ${result.exitCode}`);
    }
    if (!result.stdout.includes("5")) {
      throw new Error("应包含请求总数 5");
    }
    console.log("PASS: 用例 1 — 总体统计包含请求总数");
    return true;
  } finally {
    cleanup(tmpdir);
  }
}

// ============================================================
// 用例 2: top — Top IP 排行
// ============================================================
function testTopByIp() {
  const { tmpdir, file } = createTempLogFile(SAMPLE_LOG_LINES);
  try {
    const result = runCLI(`top "${file}" --by ip`);
    if (result.exitCode !== 0) {
      throw new Error(`top 应返回 0，实际 ${result.exitCode}`);
    }
    if (!result.stdout.includes("192.168.1.1")) {
      throw new Error("排行第一应为 192.168.1.1（3 次请求）");
    }
    if (!result.stdout.includes("3")) {
      throw new Error("应显示请求次数 3");
    }
    console.log("PASS: 用例 2 — Top IP 排行正确");
    return true;
  } finally {
    cleanup(tmpdir);
  }
}

// ============================================================
// 用例 3: errors — 错误请求列表
// ============================================================
function testErrorsListed() {
  const { tmpdir, file } = createTempLogFile(SAMPLE_LOG_LINES);
  try {
    const result = runCLI(`errors "${file}"`);
    if (result.exitCode !== 0) {
      throw new Error(`errors 应返回 0，实际 ${result.exitCode}`);
    }
    if (!result.stdout.includes("404")) {
      throw new Error("应包含 404 错误");
    }
    if (!result.stdout.includes("500")) {
      throw new Error("应包含 500 错误");
    }
    if (result.stdout.includes("200")) {
      throw new Error("不应包含 2xx 请求");
    }
    console.log("PASS: 用例 3 — 错误请求正确列出");
    return true;
  } finally {
    cleanup(tmpdir);
  }
}

// ============================================================
// 用例 4: stats — 状态码分布统计
// ============================================================
function testStatsDistribution() {
  const { tmpdir, file } = createTempLogFile(SAMPLE_LOG_LINES);
  try {
    const result = runCLI(`stats "${file}"`);
    if (result.exitCode !== 0) {
      throw new Error(`stats 应返回 0，实际 ${result.exitCode}`);
    }
    if (!result.stdout.includes("200")) {
      throw new Error("应包含 200 状态码");
    }
    if (!result.stdout.includes("404")) {
      throw new Error("应包含 404 状态码");
    }
    if (!result.stdout.includes("500")) {
      throw new Error("应包含 500 状态码");
    }
    console.log("PASS: 用例 4 — 状态码分布统计正确");
    return true;
  } finally {
    cleanup(tmpdir);
  }
}

// TODO: 候选人请在此扩展更多测试用例（目标 ≥ 8 个）


function run() {
  console.log("Running acceptance tests for log-analyzer (Node.js)\n");

  const tests = [
    { name: "summary total requests", fn: testSummaryTotalRequests },
    { name: "top by ip", fn: testTopByIp },
    { name: "errors listed", fn: testErrorsListed },
    { name: "stats distribution", fn: testStatsDistribution },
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
