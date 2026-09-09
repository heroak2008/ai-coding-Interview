/**
 * csv-query tests (Node.js)
 *
 * 在临时 CSV 文件上运行 CLI 命令并验证输出。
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
 * 创建包含 8 行测试数据的临时 CSV 文件。
 *
 * 数值列（age/score）刻意混合一位数、两位数、三位数：
 * score 含 9 与 100/105，字符串序（"100" < "105" < "9" < "95" ...）
 * 与数值序不同，用于区分字典序与数值序两种实现。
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
    "Frank,8,Beijing,100\n",
    "Grace,41,Guangzhou,9\n",
    "Henry,19,Shenzhen,105\n",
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
// 用例 3: sort 数值列必须按数值序而非字符串序（暴露用例）
// ============================================================
function testSortNumericOrder() {
  const { tmpdir, csvPath } = createTempCSV();
  try {
    const result = runQuery(`sort --csv "${csvPath}" --by score --order asc`);
    if (result.exitCode !== 0) {
      throw new Error(`sort 应返回 0，实际 ${result.exitCode}`);
    }
    const lines = result.stdout.trim().split("\n").filter(l => l.trim());
    if (lines.length < 2) {
      throw new Error("应有表头和至少1行数据");
    }
    const data = lines.slice(1);
    if (data.length !== 8) {
      throw new Error(`应输出全部 8 行数据，实际 ${data.length} 行`);
    }
    const firstData = data[0];
    const lastData = data[data.length - 1];
    if (!firstData.includes("Grace")) {
      throw new Error(
        `数值升序第一行应为 Grace (score=9)，实际: ${firstData}` +
        "（数值列被按字符串比较时 \"100\"/\"105\" < \"9\"，请检查排序键的类型处理）"
      );
    }
    if (!lastData.includes("Henry")) {
      throw new Error(
        `数值升序最后一行应为 Henry (score=105)，实际: ${lastData}` +
        "（数值列被按字符串比较时 \"100\"/\"105\" < \"9\"，请检查排序键的类型处理）"
      );
    }
    console.log("PASS: 用例 3 — sort 数值列按数值序排序（9 < 100）");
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

// ============================================================
// 用例 5: sort 文本列按字典序
// ============================================================
function testSortTextColumn() {
  const { tmpdir, csvPath } = createTempCSV();
  try {
    const result = runQuery(`sort --csv "${csvPath}" --by name --order asc`);
    if (result.exitCode !== 0) {
      throw new Error(`sort 应返回 0，实际 ${result.exitCode}`);
    }
    const lines = result.stdout.trim().split("\n").filter(l => l.trim());
    const data = lines.slice(1);
    if (data.length !== 8) {
      throw new Error(`应输出全部 8 行数据，实际 ${data.length} 行`);
    }
    if (!data[0].includes("Alice")) {
      throw new Error(`字典序第一行应为 Alice，实际: ${data[0]}`);
    }
    if (!data[data.length - 1].includes("Henry")) {
      throw new Error(`字典序最后一行应为 Henry，实际: ${data[data.length - 1]}`);
    }
    console.log("PASS: 用例 5 — sort 文本列按字典序排序");
    return true;
  } finally {
    cleanupTempCSV(tmpdir);
  }
}

// ============================================================
// 用例 6: aggregate 数值聚合
// ============================================================
function testAggregateAvg() {
  const { tmpdir, csvPath } = createTempCSV();
  try {
    const result = runQuery(
      `aggregate --csv "${csvPath}" --column score --op avg`
    );
    if (result.exitCode !== 0) {
      throw new Error(
        `aggregate 应返回 0，实际 ${result.exitCode}（stderr: ${result.stderr.trim()}）`
      );
    }
    const expected = ((85 + 92 + 78 + 88 + 95 + 100 + 9 + 105) / 8).toFixed(2); // 81.50
    if (!result.stdout.includes(expected)) {
      throw new Error(`应输出均值 ${expected}，实际输出: ${result.stdout.trim()}`);
    }
    console.log("PASS: 用例 6 — aggregate --op avg 输出全体均值");
    return true;
  } finally {
    cleanupTempCSV(tmpdir);
  }
}

// ============================================================
// 用例 7: aggregate 非法列/非法操作符错误处理
// ============================================================
function testAggregateInvalidArgs() {
  const { tmpdir, csvPath } = createTempCSV();
  try {
    let result = runQuery(
      `aggregate --csv "${csvPath}" --column nonexistent --op avg`
    );
    if (result.exitCode !== 2) {
      throw new Error(`列不存在应返回 2，实际 ${result.exitCode}`);
    }
    result = runQuery(
      `aggregate --csv "${csvPath}" --column score --op median`
    );
    if (result.exitCode !== 2) {
      throw new Error(`非法操作符应返回 2，实际 ${result.exitCode}`);
    }
    console.log("PASS: 用例 7 — aggregate 非法列/非法操作符返回 exit 2");
    return true;
  } finally {
    cleanupTempCSV(tmpdir);
  }
}

// TODO: 候选人请在此扩展更多测试用例（目标 ≥ 12 个）


function run() {
  console.log("Running acceptance tests for csv-query (Node.js)\n");

  const tests = [
    { name: "select columns", fn: testSelectColumns },
    { name: "filter condition", fn: testFilterCondition },
    { name: "sort numeric order", fn: testSortNumericOrder },
    { name: "invalid column", fn: testInvalidColumn },
    { name: "sort text column", fn: testSortTextColumn },
    { name: "aggregate avg", fn: testAggregateAvg },
    { name: "aggregate invalid args", fn: testAggregateInvalidArgs },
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
