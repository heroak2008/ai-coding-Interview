/**
 * todo-cli tests (Node.js)
 *
 * 在临时数据文件上运行 CLI 命令并验证输出。
 * 候选人需要将测试从 7 个扩展到 10+ 个。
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

// ============================================================
// 用例 5: edit — 编辑待办标题（F9，含边界：编辑不存在的 id）
// ============================================================
function testEditTitle() {
  const { tmpdir, file } = createTempFile([
    { id: 1, title: "买牛奶", done: false, priority: "medium" },
  ]);
  try {
    let result = runCLI(`edit 1 "买酸奶" --file "${file}"`);
    if (result.exitCode !== 0) {
      throw new Error(`edit 应返回 0，实际 ${result.exitCode}`);
    }
    if (!result.stdout.includes("Updated #1")) {
      throw new Error("应输出 Updated #1 确认信息");
    }
    if (!result.stdout.includes("买牛奶") || !result.stdout.includes("买酸奶")) {
      throw new Error("确认信息应包含旧标题和新标题");
    }
    result = runCLI(`list --file "${file}"`);
    if (!result.stdout.includes("买酸奶")) {
      throw new Error("list 应显示修改后的标题");
    }
    // 边界：编辑不存在的 id 应输出错误并以退出码 1 结束
    result = runCLI(`edit 99 "不存在" --file "${file}"`);
    if (result.exitCode !== 1) {
      throw new Error(`edit 不存在的 id 应返回 1，实际 ${result.exitCode}`);
    }
    if (!result.stderr.includes("错误") && !result.stderr.toLowerCase().includes("not found")) {
      throw new Error("应输出错误消息");
    }
    console.log("PASS: 用例 5 — 编辑待办标题（含不存在 id 边界）");
    return true;
  } finally {
    cleanup(tmpdir);
  }
}

// ============================================================
// 用例 6: clear --force — 清空已完成待办（F10）
// ============================================================
function testClearCompleted() {
  const { tmpdir, file } = createTempFile([
    { id: 1, title: "买牛奶", done: true, priority: "medium" },
    { id: 2, title: "写周报", done: false, priority: "high" },
  ]);
  try {
    let result = runCLI(`clear --force --file "${file}"`);
    if (result.exitCode !== 0) {
      throw new Error(`clear 应返回 0，实际 ${result.exitCode}`);
    }
    if (!result.stdout.includes("Cleared 1 completed todo(s).")) {
      throw new Error("应输出 Cleared 1 completed todo(s).");
    }
    result = runCLI(`list --file "${file}"`);
    if (!result.stdout.includes("写周报")) {
      throw new Error("未完成项应保留");
    }
    if (result.stdout.includes("买牛奶")) {
      throw new Error("已完成项应被清除");
    }
    if (!result.stdout.includes("#2")) {
      throw new Error("未完成项 id 应保持不变");
    }
    console.log("PASS: 用例 6 — 清空已完成待办（--force）");
    return true;
  } finally {
    cleanup(tmpdir);
  }
}

// ============================================================
// 用例 7: id 永不复用 — remove 最大 id 后再 add 不复用已分配 id
// ============================================================
function testIdNeverReused() {
  const { tmpdir, file } = createTempFile();
  try {
    for (const title of ["任务A", "任务B", "任务C"]) {
      const r = runCLI(`add "${title}" --file "${file}"`);
      if (r.exitCode !== 0) {
        throw new Error(`add 应返回 0，实际 ${r.exitCode}`);
      }
    }
    let result = runCLI(`remove 3 --file "${file}"`);
    if (result.exitCode !== 0) {
      throw new Error(`remove 应返回 0，实际 ${result.exitCode}`);
    }
    result = runCLI(`add "任务D" --file "${file}"`);
    if (result.exitCode !== 0) {
      throw new Error(`add 应返回 0，实际 ${result.exitCode}`);
    }
    const m = result.stdout.match(/#(\d+)/);
    const actual = m ? m[1] : "?";
    if (actual !== "4") {
      throw new Error(
        `id 一旦分配永不复用：预期 4 实际 ${actual}（若为预置实现缺陷，候选人应定位修复）`
      );
    }
    console.log("PASS: 用例 7 — id 永不复用（remove 后再 add 不复用已分配 id）");
    return true;
  } finally {
    cleanup(tmpdir);
  }
}

// TODO: 候选人请在此扩展更多测试用例（目标 ≥ 10 个）


function run() {
  console.log("Running acceptance tests for todo-cli (Node.js)\n");

  const tests = [
    { name: "add and persist", fn: testAddAndPersist },
    { name: "list empty", fn: testListEmpty },
    { name: "done marks item", fn: testDoneMarksItem },
    { name: "remove missing id", fn: testRemoveMissingId },
    { name: "edit title", fn: testEditTitle },
    { name: "clear completed", fn: testClearCompleted },
    { name: "id never reused", fn: testIdNeverReused },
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
