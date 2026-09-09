/**
 * habit-tracker tests (Node.js)
 *
 * 在临时存储上直接调用命令函数并验证输出。
 * 候选人需要将测试从 3 个扩展到 8+ 个。
 */

const path = require("path");

const PROJECT_DIR = path.resolve(__dirname, "..", "..");
const CANDIDATE_DIR = process.env.CANDIDATE_PROJECT_DIR
  ? path.resolve(process.env.CANDIDATE_PROJECT_DIR)
  : path.join(PROJECT_DIR, "nodejs");

const { HabitStore } = require(path.join(CANDIDATE_DIR, "storage", "habitstore"));
const habitMod = require(path.join(CANDIDATE_DIR, "commands", "habit"));
const storeMod = require(path.join(CANDIDATE_DIR, "storage", "habitstore"));

let passed = 0;
let total = 0;

// ============================================================
// 造数工具 — 与题库侧 TempHabitStore（python）保持一致的数据语义
// ============================================================
function dateNDaysAgo(n) {
  const d = new Date();
  d.setDate(d.getDate() - n);
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  return `${y}-${m}-${day}`;
}

const { CheckIn } = require(path.join(CANDIDATE_DIR, "models", "habit"));

function createTempStore() {
  const store = new HabitStore();
  store.addHabit("背单词", 30);
  store.addHabit("运动", 21);
  store.addHabit("早睡", 14);
  // 背单词：近 7 天每天打卡（密度 7/30 ≈ 0.23，用例 3 断言值）。
  // 注意：不预置"运动"的打卡 —— 用例 2 会对"运动"以当天日期打卡。
  for (let i = 0; i < 7; i++) {
    store._checkins.push(new CheckIn("背单词", dateNDaysAgo(6 - i), ""));
  }
  return store;
}

function runCmd(fn, args) {
  const tmpStore = createTempStore();
  storeMod.store = tmpStore;
  habitMod.store = tmpStore;
  const origLog = console.log;
  const origErr = console.error;
  let output = "";
  console.log = (...a) => { output += a.join(" ") + "\n"; };
  console.error = (...a) => { output += a.join(" ") + "\n"; };
  try {
    fn(args);
    return { exitCode: 0, stdout: output };
  } catch (e) {
    return { exitCode: 1, stdout: output };
  } finally {
    console.log = origLog;
    console.error = origErr;
  }
}

// ============================================================
// 用例 1: add habit
// ============================================================
function testAddHabit() {
  const result = runCmd(habitMod.cmdAdd, { name: "冥想", target: 10 });
  if (!result.stdout.includes("冥想")) throw new Error("应包含习惯名称");
  console.log("PASS: 用例 1 — add 添加习惯正常工作");
  return true;
}

// ============================================================
// 用例 2: checkin
// ============================================================
function testCheckin() {
  const tmpStore = createTempStore();
  storeMod.store = tmpStore;
  habitMod.store = tmpStore;
  const origLog = console.log;
  let output = "";
  console.log = (...a) => { output += a.join(" ") + "\n"; };
  try {
    habitMod.cmdCheckin({ habit: "运动", date: null, note: "" });
  } finally {
    console.log = origLog;
  }
  if (!output.includes("运动")) throw new Error("应包含习惯名称");
  console.log("PASS: 用例 2 — checkin 打卡正常工作");
  return true;
}

// ============================================================
// 用例 3: report 打卡密度
// ============================================================
function testReportDensity() {
  const out = runCmd(habitMod.cmdReport, { period: "week" });
  if (!out.stdout.includes("0.23")) throw new Error(`背单词打卡密度应约为0.23，实际: ${out.stdout}`);
  console.log("PASS: 用例 3 — report 打卡密度计算");
  return true;
}

// TODO: 候选人请在此扩展更多测试用例（目标 ≥ 8 个）


function run() {
  console.log("Running acceptance tests for habit-tracker (Node.js)\n");

  const tests = [
    { name: "add habit", fn: testAddHabit },
    { name: "checkin", fn: testCheckin },
    { name: "report density", fn: testReportDensity },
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
