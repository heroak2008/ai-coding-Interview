/**
 * habit-tracker tests (Node.js)
 *
 * 在临时存储上运行 CLI 命令并验证输出。
 * 候选人需要将测试从 4 个扩展到 8+ 个。
 */

const { execSync } = require("child_process");
const path = require("path");

const PROJECT_DIR = path.resolve(__dirname, "..", "..");
const NODEJS_DIR = path.join(PROJECT_DIR, "nodejs");
const INDEX_JS = path.join(NODEJS_DIR, "index.js");

let passed = 0;
let total = 0;

/**
 * 运行 habit-tracker CLI。
 */
function runCli(args) {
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

// ============================================================
// 用例 1: add habit
// ============================================================
function testAddHabit() {
  const result = runCli('add --name "背单词" --target 30');
  if (result.exitCode !== 0) {
    throw new Error(`add 应返回 0，实际 ${result.exitCode}`);
  }
  if (!result.stdout.includes("背单词")) {
    throw new Error("应包含习惯名称");
  }
  console.log("PASS: 用例 1 — add 添加习惯正常工作");
  return true;
}

// ============================================================
// 用例 2: checkin
// ============================================================
function testCheckin() {
  runCli('add --name "运动" --target 21');
  const result = runCli('checkin --habit "运动"');
  if (result.exitCode !== 0) {
    throw new Error(`checkin 应返回 0，实际 ${result.exitCode}`);
  }
  if (!result.stdout.includes("运动")) {
    throw new Error("应包含习惯名称");
  }
  console.log("PASS: 用例 2 — checkin 打卡正常工作");
  return true;
}

// ============================================================
// 用例 3: streak
// ============================================================
function testStreak() {
  runCli('add --name "早睡" --target 14');
  runCli('checkin --habit "早睡"');
  const result = runCli('streak --habit "早睡"');
  if (result.exitCode !== 0) {
    throw new Error(`streak 应返回 0，实际 ${result.exitCode}`);
  }
  if (!result.stdout.includes("1")) {
    throw new Error("连续天数应包含 1");
  }
  console.log("PASS: 用例 3 — streak 显示连续天数");
  return true;
}

// ============================================================
// 用例 4: habit not found
// ============================================================
function testHabitNotFound() {
  const result = runCli('checkin --habit "不存在的习惯"');
  if (result.exitCode === 0) {
    throw new Error("不存在的习惯应返回非零退出码");
  }

  console.log("PASS: 用例 4 — 不存在的习惯返回非零退出码");
  return true;
}

// TODO: 候选人请在此扩展更多测试用例（目标 ≥ 8 个）


function run() {
  console.log("Running acceptance tests for habit-tracker (Node.js)\n");

  const tests = [
    { name: "add habit", fn: testAddHabit },
    { name: "checkin", fn: testCheckin },
    { name: "streak", fn: testStreak },
    { name: "habit not found", fn: testHabitNotFound },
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