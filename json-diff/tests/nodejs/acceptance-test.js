/**
 * json-diff tests (Node.js)
 *
 * 在临时 JSON 文件对上运行 CLI 命令并验证输出。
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

// ================================================================
// TODO: 候选人请在此扩展更多测试用例（目标 8+ 个）
//
// 建议补充：
// - 嵌套路径差异输出正确的路径格式（如 a.b.c: changed）
// - keys 命令双方都有独有键
// - keys 命令完全相同键
// - summary 命令输出正确的统计数字
// - strict 模式下字符串和数字区分，非 strict 模式下不区分
// - 文件不存在时返回退出码 1
// - 无效 JSON 文件返回退出码 1
// - 顶层非对象 JSON 返回退出码 1
// ================================================================


function run() {
  console.log("Running acceptance tests for json-diff (Node.js)\n");

  const tests = [
    { name: "identical files", fn: testIdenticalFiles },
    { name: "changed value", fn: testOneChangedValue },
    { name: "missing key", fn: testMissingKey },
    { name: "type mismatch strict", fn: testTypeMismatchStrict },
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
