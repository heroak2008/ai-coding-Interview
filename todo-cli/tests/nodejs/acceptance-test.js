/**
 * todo-cli tests (Node.js)
 *
 * 在临时数据文件上运行 CLI 命令并验证输出。
 * 候选人需要将测试从 4 个扩展到 8+ 个。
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
 * 运行 todo-cli。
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
 * 创建临时数据文件。
 */
function createTempFile(items = []) {
  const tmpdir = fs.mkdtempSync(path.join(os.tmpdir(), "todo_cli_test_"));
  const file = path.join(tmpdir, "todos.json");
  if (items.length > 0) {
    fs.writeFileSync(file, JSON.stringify(items), "utf-8");
  }
  return { tmpdir, file };
}

function cleanup(tmpdir) {
  fs.rmSync(tmpdir, { recursive: true, force: true });
}

// ============================================================
// 用例 1: add and persist — 添加待办并持久化
// ============================================================
function testAddAndPersist() {
  const { tmpdir, file } = createTempFile();
  try {
    let result = runCLI(`add "买牛奶" --file "${file}"`);
    if (result.exitCode !== 0) {
      throw new Error(`add 应返回 0，实际 ${result.exitCode}`);
    }
    if (!result.stdout.includes("Added")) {
      throw new Error("应输出 Added 确认信息");
    }
    if (!result.stdout.includes("#1")) {
      throw new Error("应包含新待办的 id #1");
    }
    // 再次运行 list，验证数据已持久化
    result = runCLI(`list --file "${file}"`);
    if (!result.stdout.includes("买牛奶")) {
      throw new Error("list 应显示已添加的待办");
    }
    console.log("PASS: 用例 1 — 添加待办并持久化");
    return true;
  } finally {
    cleanup(tmpdir);
  }
}

// ============================================================
// 用例 2: list empty — 空列表提示
// ============================================================
function testListEmpty() {
  const { tmpdir, file } = createTempFile();
  try {
    const result = runCLI(`list --file "${file}"`);
    if (result.exitCode !== 0) {
      throw new Error(`list 应返回 0，实际 ${result.exitCode}`);
    }
    if (!result.stdout.includes("No todos")) {
      throw new Error("空列表应输出 No todos 提示");
    }
    console.log("PASS: 用例 2 — 空列表提示正确");
    return true;
  } finally {
    cleanup(tmpdir);
  }
}

// ============================================================
// 用例 3: done marks item — 标记完成
// ============================================================
function testDoneMarksItem() {
  const { tmpdir, file } = createTempFile([
    { id: 1, title: "买牛奶", done: false, priority: "medium" },
  ]);
  try {
    let result = runCLI(`done 1 --file "${file}"`);
    if (result.exitCode !== 0) {
      throw new Error(`done 应返回 0，实际 ${result.exitCode}`);
    }
    if (!result.stdout.includes("Done")) {
      throw new Error("应输出 Done 确认信息");
    }
    result = runCLI(`list --file "${file}"`);
    if (!result.stdout.includes("[x]")) {
      throw new Error("list 中应显示已完成标记 [x]");
    }
    console.log("PASS: 用例 3 — 标记完成正确");
    return true;
  } finally {
    cleanup(tmpdir);
  }
}

// ============================================================
// 用例 4: remove missing id — 删除不存在的 id
// ============================================================
function testRemoveMissingId() {
  const { tmpdir, file } = createTempFile();
  try {
    const result = runCLI(`remove 99 --file "${file}"`);
    if (result.exitCode !== 1) {
      throw new Error(`remove 不存在的 id 应返回 1，实际 ${result.exitCode}`);
    }
    if (!result.stderr.includes("错误") && !result.stderr.toLowerCase().includes("not found")) {
      throw new Error("应输出错误消息");
    }
    console.log("PASS: 用例 4 — 删除不存在的 id 正确报错");
    return true;
  } finally {
    cleanup(tmpdir);
  }
}

// TODO: 候选人请在此扩展更多测试用例（目标 ≥ 8 个）


function run() {
  console.log("Running acceptance tests for todo-cli (Node.js)\n");

  const tests = [
    { name: "add and persist", fn: testAddAndPersist },
    { name: "list empty", fn: testListEmpty },
    { name: "done marks item", fn: testDoneMarksItem },
    { name: "remove missing id", fn: testRemoveMissingId },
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
