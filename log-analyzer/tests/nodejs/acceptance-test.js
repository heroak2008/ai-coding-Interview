/**
 * log-analyzer tests (Node.js)
 *
 * 在临时访问日志文件上运行 CLI 命令并验证输出。
 * 候选人需要将测试从 7 个扩展到 12+ 个。
 */

const { execSync } = require("child_process");
const fs = require("fs");
const os = require("os");
const path = require("path");

const PROJECT_DIR = path.resolve(__dirname, "..", "..");
const NODEJS_DIR = process.env.CANDIDATE_PROJECT_DIR
  ? path.resolve(process.env.CANDIDATE_PROJECT_DIR)
  : path.join(PROJECT_DIR, "nodejs");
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

// 默认夹具：Combined/Common 混合格式 + 跨小时边界时间戳 + 畸形行/空行。
// 数据全部为固定字面量（不依赖时钟/随机）。8 条有效请求中：
// - 23:59:59 应归入 23 时桶、00:00:01 应归入 00 时桶（小时分桶边界）
// - 172.16.0.9 的 301 行为 Common 格式（无 referer/user-agent 尾部字段）
// - 状态码混合 200/301/404/500/502，覆盖 2xx/3xx/4xx/5xx 四个分组
// - 1 条残缺行 + 1 条空行：应跳过不崩溃（有效请求计数不受影响）
const SAMPLE_LOG_LINES = [
  '192.168.1.1 - - [23/Jul/2026:10:15:01 +0800] "GET /index.html HTTP/1.1" 200 1024 "-" "Mozilla/5.0"',
  '192.168.1.1 - - [23/Jul/2026:10:15:02 +0800] "GET /style.css HTTP/1.1" 200 512 "-" "Mozilla/5.0"',
  '10.0.0.2 - - [23/Jul/2026:11:02:10 +0800] "POST /api/login HTTP/1.1" 404 128 "-" "curl/8.0"',
  '10.0.0.3 - - [23/Jul/2026:11:05:44 +0800] "GET /api/users HTTP/1.1" 500 256 "-" "Mozilla/5.0"',
  '192.168.1.1 - - [23/Jul/2026:12:30:00 +0800] "GET /missing HTTP/1.1" 404 64 "-" "Mozilla/5.0"',
  '172.16.0.9 - - [23/Jul/2026:09:45:30 +0800] "GET /old-page HTTP/1.1" 301 0',
  '203.0.113.7 - - [23/Jul/2026:23:59:59 +0800] "GET /checkout HTTP/1.1" 200 2048 "-" "Mozilla/5.0"',
  '203.0.113.7 - - [24/Jul/2026:00:00:01 +0800] "POST /checkout/pay HTTP/1.1" 502 320 "-" "Mozilla/5.0"',
  'this line is malformed and must be skipped',
  '',
];

// 纯 Common Log Format 夹具（F10 多格式自动识别）：5 条请求均无尾部字段
const SAMPLE_COMMON_LOG_LINES = [
  '172.16.0.9 - - [23/Jul/2026:09:45:30 +0800] "GET /old-page HTTP/1.1" 301 0',
  '172.16.0.9 - - [23/Jul/2026:09:45:31 +0800] "GET /old-page?from=nav HTTP/1.1" 301 0',
  '172.16.0.4 - - [23/Jul/2026:09:46:02 +0800] "GET /home HTTP/1.1" 200 512',
  '172.16.0.4 - - [23/Jul/2026:09:47:15 +0800] "GET /about HTTP/1.1" 200 256',
  '172.16.0.9 - - [23/Jul/2026:09:48:40 +0800] "GET /gone HTTP/1.1" 410 96',
];

// F9: JSON Lines 格式样例（与 SAMPLE_LOG_LINES 前 5 条等价的 5 条请求）
const SAMPLE_JSONL_LINES = [
  '{"ip": "192.168.1.1", "time": "2026-07-23T10:15:01+08:00", "method": "GET", "path": "/index.html", "status": 200, "bytes": 1024}',
  '{"ip": "192.168.1.1", "time": "2026-07-23T10:15:02+08:00", "method": "GET", "path": "/style.css", "status": 200, "bytes": 512}',
  '{"ip": "10.0.0.2", "time": "2026-07-23T11:02:10+08:00", "method": "POST", "path": "/api/login", "status": 404, "bytes": 128}',
  '{"ip": "10.0.0.3", "time": "2026-07-23T11:05:44+08:00", "method": "GET", "path": "/api/users", "status": 500, "bytes": 256}',
  '{"ip": "192.168.1.1", "time": "2026-07-23T12:30:00+08:00", "method": "GET", "path": "/missing", "status": 404, "bytes": 64}',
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
      throw new Error(`summary 应返回 0，实际 ${result.exitCode}: ${result.stderr}`);
    }
    if (!result.stdout.includes("8")) {
      throw new Error("应包含有效请求总数 8（1 条畸形行 + 1 条空行不计入）");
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
      throw new Error(`top 应返回 0，实际 ${result.exitCode}: ${result.stderr}`);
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
      throw new Error(`errors 应返回 0，实际 ${result.exitCode}: ${result.stderr}`);
    }
    if (!result.stdout.includes("404")) {
      throw new Error("应包含 404 错误");
    }
    if (!result.stdout.includes("500")) {
      throw new Error("应包含 500 错误");
    }
    if (!result.stdout.includes("502")) {
      throw new Error("应包含 502 错误");
    }
    if (result.stdout.includes("200")) {
      throw new Error("不应包含 2xx 请求");
    }
    if (result.stdout.includes("301")) {
      throw new Error("不应包含 3xx 请求");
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
      throw new Error(`stats 应返回 0，实际 ${result.exitCode}: ${result.stderr}`);
    }
    if (!result.stdout.includes("200")) {
      throw new Error("应包含 200 状态码");
    }
    if (!result.stdout.includes("301")) {
      throw new Error("应包含 301 状态码");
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

// ============================================================
// 用例 5: summary --by-hour — 23 时与 00 时边界分桶正确（暴露用例）
// ============================================================
function testByHourBoundaryBuckets() {
  /**
   * 用例 5: 按小时聚合时 23:59:59 与 00:00:01 分属 23 时与 00 时桶
   *
   * 小时分桶规则是按时间戳向下取整（floor）到所在小时：
   * 23:59:59 属于 23 时桶、次日 00:00:01 属于 00 时桶。
   * 若实现把含分/秒的时间戳向上进位到下一小时（ceil），
   * 23 时的请求会被错误计入 00 时桶——请检查存储层
   * hourBucket 的小时取整逻辑。
   */
  const { tmpdir, file } = createTempLogFile(SAMPLE_LOG_LINES);
  try {
    const result = runCLI(`summary "${file}" --by-hour`);
    if (result.exitCode !== 0) {
      throw new Error(`summary --by-hour 应返回 0，实际 ${result.exitCode}: ${result.stderr}`);
    }
    // F5 约定的小时行格式：hour=HH count=N（HH 两位零填充）
    const buckets = {};
    const re = /hour=(\d{2})\s+count=(\d+)/g;
    let m;
    while ((m = re.exec(result.stdout)) !== null) {
      buckets[m[1]] = parseInt(m[2], 10);
    }
    if (Object.keys(buckets).length === 0) {
      throw new Error(
        `未找到 hour=HH count=N 格式的小时分桶行，实际输出:\n${result.stdout}` +
        "（F5 约定 --by-hour 按小时输出 hour=HH count=N，HH 为两位零填充）"
      );
    }
    // 夹具含 23:59:59 的 GET /checkout 与次日 00:00:01 的 POST /checkout/pay，
    // 正确分桶下 23 时桶 = 1 条、00 时桶 = 1 条
    if (buckets["23"] !== 1) {
      throw new Error(
        `23 时桶应恰好包含 1 条请求（23:59:59 的 GET /checkout），` +
        `实际 23 时桶 = ${buckets["23"] || 0} 条，完整分桶: ${JSON.stringify(buckets)}` +
        "（小时分桶应向下取整到所在小时——若 23 时桶计数为 0，" +
        "请检查存储层 hourBucket 是否把含分/秒的时间戳向上进位到了下一个整点）"
      );
    }
    if (buckets["00"] !== 1) {
      throw new Error(
        `00 时桶应恰好包含 1 条请求（00:00:01 的 POST /checkout/pay），` +
        `实际 00 时桶 = ${buckets["00"] || 0} 条，完整分桶: ${JSON.stringify(buckets)}` +
        "（小时分桶应向下取整到所在小时——若 00 时桶计数为 2，" +
        "说明 23:59:59 被向上进位错误计入了 00 时桶）"
      );
    }
    console.log("PASS: 用例 5 — 23:59:59 与 00:00:01 分属 23 时与 00 时桶");
    return true;
  } finally {
    cleanup(tmpdir);
  }
}

// ============================================================
// 用例 6: Common Log Format — 多格式自动识别（F10）
// ============================================================
function testCommonFormatAutodetected() {
  const { tmpdir, file } = createTempLogFile(SAMPLE_COMMON_LOG_LINES);
  try {
    const result = runCLI(`summary "${file}"`);
    if (result.exitCode !== 0) {
      throw new Error(`Common 格式 summary 应返回 0，实际 ${result.exitCode}: ${result.stderr}`);
    }
    if (!result.stdout.includes("5")) {
      throw new Error("Common 格式应统计出请求总数 5");
    }
    const r2 = runCLI(`errors "${file}"`);
    if (r2.exitCode !== 0) {
      throw new Error(`Common 格式 errors 应返回 0，实际 ${r2.exitCode}`);
    }
    if (!r2.stdout.includes("410")) {
      throw new Error("Common 格式应正确识别 410 错误请求");
    }
    console.log("PASS: 用例 6 — Common Log Format 自动识别");
    return true;
  } finally {
    cleanup(tmpdir);
  }
}

// ============================================================
// 用例 7: JSON Lines 格式（F9）— 自动识别并正常统计
// ============================================================
function testJsonlFormatSummary() {
  const { tmpdir, file } = createTempLogFile(SAMPLE_JSONL_LINES);
  try {
    const result = runCLI(`summary "${file}"`);
    if (result.exitCode !== 0) {
      throw new Error(`JSONL 文件 summary 应返回 0，实际 ${result.exitCode}`);
    }
    if (!result.stdout.includes("5")) {
      throw new Error("JSONL 格式应统计出请求总数 5");
    }
    const r2 = runCLI(`errors "${file}"`);
    if (r2.exitCode !== 0 || !r2.stdout.includes("404") || !r2.stdout.includes("500")) {
      throw new Error("JSONL 格式应正确识别错误请求");
    }
    console.log("PASS: 用例 7 — JSON Lines 格式自动识别");
    return true;
  } finally {
    cleanup(tmpdir);
  }
}

// TODO: 候选人请在此扩展更多测试用例（目标 ≥ 12 个）


function run() {
  console.log("Running acceptance tests for log-analyzer (Node.js)\n");

  const tests = [
    { name: "summary total requests", fn: testSummaryTotalRequests },
    { name: "top by ip", fn: testTopByIp },
    { name: "errors listed", fn: testErrorsListed },
    { name: "stats distribution", fn: testStatsDistribution },
    { name: "by-hour boundary buckets", fn: testByHourBoundaryBuckets },
    { name: "common format autodetected", fn: testCommonFormatAutodetected },
    { name: "jsonl format summary", fn: testJsonlFormatSummary },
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
