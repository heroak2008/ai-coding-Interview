/**
 * csv-query tests (Node.js)
 *
 * 在临时 CSV 文件上运行 CLI 命令并验证输出。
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
 * 在指定工作目录运行 csv-query CLI。
 */
function runQuery(args) {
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
 * 创建包含 5 行测试数据的临时 CSV 文件。
 */
function createTempCSV() {
  const tmpdir = fs.mkdtempSync(path.join(os.tmpdir(), "csv_query_test_"));
  const csvPath = path.join(tmpdir, "test.csv");

  const header = "name,age,city,score\n";
  const rows = [
    "Alice,30,Beijing,85\n",
    "Bob,25,Shanghai,92\n",
    "Charlie,35,Beijing,78\n",
    "Diana,28,Guangzhou,88\n",
    "Eve,22,Shanghai,95\n",
  ];

  fs.writeFileSync(csvPath, header + rows.join(""), "utf-8");

  return { tmpdir, csvPath };
}

function cleanupTempCSV(tmpdir) {
  fs.rmSync(tmpdir, { recursive: true, force: true });
}

// ============================================================
// 用例 1: select columns
// ============================================================
function testSelectColumns() {
  const { tmpdir, csvPath } = createTempCSV();
  try {
    const result = runQuery(`select --csv "${csvPath}" --columns name,age`);
    if (result.exitCode !== 0) {
      throw new Error(`select 应返回 0，实际 ${result.exitCode}`);
    }
    if (!result.stdout.includes("Alice")) {
      throw new Error("应包含 Alice");
    }
    if (!result.stdout.includes("30")) {
      throw new Error("应包含年龄 30");
    }
    if (result.stdout.includes("city")) {
      throw new Error("不应包含 city 列");
    }
    console.log("PASS: 用例 1 — select 选择列正常工作");
    return true;
  } finally {
    cleanupTempCSV(tmpdir);
  }
}

// ============================================================
// 用例 2: filter with condition
// ============================================================
function testFilterCondition() {
  const { tmpdir, csvPath } = createTempCSV();
  try {
    const result = runQuery(`filter --csv "${csvPath}" --where "age>25"`);
    if (result.exitCode !== 0) {
      throw new Error(`filter 应返回 0，实际 ${result.exitCode}`);
    }
    if (result.stdout.includes("Bob")) {
      throw new Error("Bob (age=25) 不应在 age>25 的结果中");
    }
    if (result.stdout.includes("Eve")) {
      throw new Error("Eve (age=22) 不应在 age>25 的结果中");
    }
    if (!result.stdout.includes("Alice")) {
      throw new Error("Alice (age=30) 应在结果中");
    }
    if (!result.stdout.includes("Charlie")) {
      throw new Error("Charlie (age=35) 应在结果中");
    }
    if (!result.stdout.includes("Diana")) {
      throw new Error("Diana (age=28) 应在结果中");
    }
    console.log("PASS: 用例 2 — filter --where 过滤条件正常工作");
    return true;
  } finally {
    cleanupTempCSV(tmpdir);
  }
}

// ============================================================
// 用例 3: sort desc
// ============================================================
function testSortDesc() {
  const { tmpdir, csvPath } = createTempCSV();
  try {
    const result = runQuery(`sort --csv "${csvPath}" --by score --order desc`);
    if (result.exitCode !== 0) {
      throw new Error(`sort 应返回 0，实际 ${result.exitCode}`);
    }
    const lines = result.stdout.trim().split("\n").filter(l => l.trim());
    if (lines.length < 2) {
      throw new Error("应有表头和至少1行数据");
    }
    const firstData = lines[1];
    const lastData = lines[lines.length - 1];
    if (!firstData.includes("Eve")) {
      throw new Error(`第一行应为 Eve (score=95)，实际: ${firstData}`);
    }
    if (!lastData.includes("Charlie")) {
      throw new Error(`最后一行应为 Charlie (score=78)，实际: ${lastData}`);
    }
    console.log("PASS: 用例 3 — sort --by score --order desc 降序排列");
    return true;
  } finally {
    cleanupTempCSV(tmpdir);
  }
}

// ============================================================
// 用例 4: invalid column name
// ============================================================
function testInvalidColumn() {
  const { tmpdir, csvPath } = createTempCSV();
  try {
    const result = runQuery(`select --csv "${csvPath}" --columns nonexistent`);
    if (result.exitCode === 0) {
      throw new Error("非法列名应返回非零退出码");
    }
    if (result.exitCode !== 2) {
      throw new Error(`非法列名应返回 2，实际 ${result.exitCode}`);
    }
    console.log("PASS: 用例 4 — 非法列名返回非零退出码");
    return true;
  } finally {
    cleanupTempCSV(tmpdir);
  }
}

// ================================================================
// TODO: 候选人请在此扩展更多测试用例（目标 8+ 个）
//
// 建议补充：
// - select 选择单列
// - select 列顺序应按照 --columns 指定的顺序
// - filter 多条件 AND (如 age>25,city=Beijing)
// - filter 无匹配结果时输出 "No rows match the filter."
// - filter 支持 >= 和 <= 操作符
// - sort --order asc 升序
// - sort 按字符串列排序（--by name）
// - sort --order 非法值返回退出码 2
// - stats 数值列输出 min/max/mean
// - stats 文本列输出 value counts
// - stats 不指定 --column 时统计所有列
// - stats 非法列名返回退出码 2
// - 文件不存在返回退出码 1
// ================================================================


function run() {
  console.log("Running acceptance tests for csv-query (Node.js)\n");

  const tests = [
    { name: "select columns", fn: testSelectColumns },
    { name: "filter condition", fn: testFilterCondition },
    { name: "sort desc", fn: testSortDesc },
    { name: "invalid column", fn: testInvalidColumn },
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
