/**
 * json-diff tests (Node.js)
 *
 * 在临时 JSON 文件对上运行 CLI 命令并验证输出。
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
 * 运行 json-diff CLI。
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
 * 创建临时 JSON 文件对。
 */
function createTempPair(data1, data2) {
  const tmpdir = fs.mkdtempSync(path.join(os.tmpdir(), "json_diff_test_"));
  const file1 = path.join(tmpdir, "a.json");
  const file2 = path.join(tmpdir, "b.json");
  fs.writeFileSync(file1, JSON.stringify(data1), "utf-8");
  fs.writeFileSync(file2, JSON.stringify(data2), "utf-8");
  return { tmpdir, file1, file2 };
}

function cleanupPair(tmpdir) {
  fs.rmSync(tmpdir, { recursive: true, force: true });
}

// ============================================================
// 用例 1: identical files — 相同文件无差异
// ============================================================
function testIdenticalFiles() {
  const { tmpdir, file1, file2 } = createTempPair(
    { a: 1, b: { c: 2 } },
    { a: 1, b: { c: 2 } }
  );
  try {
    const result = runCLI(`diff "${file1}" "${file2}"`);
    if (result.exitCode !== 0) {
      throw new Error(`diff 应返回 0，实际 ${result.exitCode}`);
    }
    if (!result.stdout.includes("No differences found")) {
      throw new Error("相同文件应输出 No differences found");
    }
    console.log("PASS: 用例 1 — 相同文件无差异");
    return true;
  } finally {
    cleanupPair(tmpdir);
  }
}

// ============================================================
// 用例 2: one changed value — 单个值变化
// ============================================================
function testOneChangedValue() {
  const { tmpdir, file1, file2 } = createTempPair(
    { x: 1, y: 2 },
    { x: 1, y: 99 }
  );
  try {
    const result = runCLI(`diff "${file1}" "${file2}"`);
    if (result.exitCode !== 0) {
      throw new Error(`diff 应返回 0，实际 ${result.exitCode}`);
    }
    if (!result.stdout.includes("y:")) {
      throw new Error("应包含 y 键的差异");
    }
    if (!result.stdout.includes("changed")) {
      throw new Error("应有 changed 类型");
    }
    console.log("PASS: 用例 2 — 单个值变化被检测");
    return true;
  } finally {
    cleanupPair(tmpdir);
  }
}

// ============================================================
// 用例 3: missing key — 键缺失检测
// ============================================================
function testMissingKey() {
  const { tmpdir, file1, file2 } = createTempPair(
    { a: 1, b: 2 },
    { a: 1 }
  );
  try {
    const result = runCLI(`keys "${file1}" "${file2}"`);
    if (result.exitCode !== 0) {
      throw new Error(`keys 应返回 0，实际 ${result.exitCode}`);
    }
    if (!result.stdout.includes("Only in")) {
      throw new Error("应包含 Only in 输出");
    }
    if (!result.stdout.includes("b")) {
      throw new Error("应指出 b 键");
    }
    console.log("PASS: 用例 3 — 键缺失被检测");
    return true;
  } finally {
    cleanupPair(tmpdir);
  }
}

// ============================================================
// 用例 4: type mismatch strict — 类型严格比较
// ============================================================
function testTypeMismatchStrict() {
  const { tmpdir, file1, file2 } = createTempPair(
    { val: "1" },
    { val: 1 }
  );
  try {
    const result = runCLI(`strict "${file1}" "${file2}"`);
    if (result.exitCode !== 0) {
      throw new Error(`strict 应返回 0，实际 ${result.exitCode}`);
    }
    const outputUpper = result.stdout.toUpperCase();
    if (!outputUpper.includes("TYPE_MISMATCH") && !result.stdout.toLowerCase().includes("type_mismatch")) {
      throw new Error("应包含 type_mismatch 差异类型");
    }
    console.log("PASS: 用例 4 — 类型严格比较正确检测类型不匹配");
    return true;
  } finally {
    cleanupPair(tmpdir);
  }
}

// ============================================================
// 用例 5: 键书写顺序不同的对象应视为相等（暴露用例）
// ============================================================
function testKeyOrderInsensitive() {
  /**
   * 用例 5: 仅键书写顺序不同的两个 JSON 对象应无差异
   *
   * JSON 对象的键在语义上无序：键集合与各键取值一致即相等，
   * 与键在文件中的书写顺序无关（顶层与嵌套层均如此）。
   * 若实现把对象键序当敏感（如递归前先比较键的书写顺序），
   * 本用例将失败——请检查存储层 deepCompare 的对象递归比较逻辑。
   */
  const { tmpdir, file1, file2 } = createTempPair(
    { name: "app", db: { host: "localhost", port: 5432, user: "admin" } },
    { db: { user: "admin", port: 5432, host: "localhost" }, name: "app" }
  );
  try {
    const result = runCLI(`diff "${file1}" "${file2}"`);
    if (result.exitCode !== 0) {
      throw new Error(`diff 应返回 0，实际 ${result.exitCode}`);
    }
    if (!result.stdout.includes("No differences found")) {
      throw new Error(
        `两个仅键书写顺序不同、键集合与取值完全一致的对象应视为相等，` +
        `实际输出差异: ${result.stdout.trim()}` +
        "（JSON 对象键序不敏感——若此处报了差异，请检查存储层 " +
        "deep_compare / deepCompare 的对象递归比较逻辑，" +
        "是否在逐键递归前先比较了键的书写顺序）"
      );
    }
    console.log("PASS: 用例 5 — 对象键书写顺序不影响比较结果");
    return true;
  } finally {
    cleanupPair(tmpdir);
  }
}

// ============================================================
// 用例 6: 嵌套类型不匹配 — strict 模式逐层报告（F9）
// ============================================================
function testNestedTypeMismatch() {
  /**
   * 用例 6: strict 对嵌套结构中同键不同类型逐层报告 type_mismatch
   * 差异路径需使用点号嵌套格式（如 config.retries）。
   */
  const { tmpdir, file1, file2 } = createTempPair(
    { config: { retries: "3", debug: false } },
    { config: { retries: 3, debug: false } }
  );
  try {
    const result = runCLI(`strict "${file1}" "${file2}"`);
    if (result.exitCode !== 0) {
      throw new Error(`strict 应返回 0，实际 ${result.exitCode}`);
    }
    if (!result.stdout.includes("config.retries")) {
      throw new Error(
        `应报告嵌套路径 config.retries 的差异，实际输出: ${result.stdout.trim()}`
      );
    }
    if (!result.stdout.toLowerCase().includes("type_mismatch")) {
      throw new Error(
        `嵌套层类型不匹配（"3" vs 3）应报 type_mismatch，实际输出: ${result.stdout.trim()}`
      );
    }
    if (result.stdout.includes("debug")) {
      throw new Error("类型一致的 debug 键不应出现在差异中");
    }
    console.log("PASS: 用例 6 — 嵌套类型不匹配以点号路径报告");
    return true;
  } finally {
    cleanupPair(tmpdir);
  }
}

// ============================================================
// 用例 7: null 与缺键区分（F10）
// ============================================================
function testNullVsMissingKey() {
  /**
   * 用例 7: {"a": null} 与 {} 必须报差异，null 值不得当作缺键处理
   * 含两段断言：null 与缺键（removed）、null 与假值 0（changed）。
   */
  let ctx = createTempPair(
    { a: 1, b: null },
    { a: 1 }
  );
  try {
    const result = runCLI(`diff "${ctx.file1}" "${ctx.file2}"`);
    if (result.exitCode !== 0) {
      throw new Error(`diff 应返回 0，实际 ${result.exitCode}`);
    }
    if (!result.stdout.includes("b:")) {
      throw new Error(
        `键 b 显式取 null 与键缺失语义不同，应报 b 的差异，` +
        `实际输出: ${result.stdout.trim()}` +
        "（null 是显式值不是缺键——命令层若用 not v / !v 之类假值判断会把 null 吞掉）"
      );
    }
    if (!result.stdout.includes("removed")) {
      throw new Error(`b 应按 removed 报告，实际输出: ${result.stdout.trim()}`);
    }
  } finally {
    cleanupPair(ctx.tmpdir);
  }
  ctx = createTempPair(
    { b: null },
    { b: 0 }
  );
  try {
    const result = runCLI(`diff "${ctx.file1}" "${ctx.file2}"`);
    if (result.exitCode !== 0) {
      throw new Error(`diff 应返回 0，实际 ${result.exitCode}`);
    }
    if (!result.stdout.includes("b:")) {
      throw new Error("null 与 0 取值不同，应报 b 的差异");
    }
    console.log("PASS: 用例 7 — null 与缺键、null 与假值正确区分");
    return true;
  } finally {
    cleanupPair(ctx.tmpdir);
  }
}

// TODO: 候选人请在此扩展更多测试用例（目标 ≥ 12 个）


function run() {
  console.log("Running acceptance tests for json-diff (Node.js)\n");

  const tests = [
    { name: "identical files", fn: testIdenticalFiles },
    { name: "changed value", fn: testOneChangedValue },
    { name: "missing key", fn: testMissingKey },
    { name: "type mismatch strict", fn: testTypeMismatchStrict },
    { name: "key order insensitive", fn: testKeyOrderInsensitive },
    { name: "nested type mismatch", fn: testNestedTypeMismatch },
    { name: "null vs missing key", fn: testNullVsMissingKey },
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
