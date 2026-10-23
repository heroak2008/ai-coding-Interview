/**
 * gpa-calculator tests (Node.js)
 *
 * 在临时存储上直接调用命令函数并验证输出。
 * 候选人需要将测试从 3 个扩展到 8+ 个。
 */

const path = require("path");
const os = require("os");
const fs = require("fs");

const PROJECT_DIR = path.resolve(__dirname, "..", "..");
const CANDIDATE_DIR = process.env.CANDIDATE_PROJECT_DIR
  ? path.resolve(process.env.CANDIDATE_PROJECT_DIR)
  : path.join(PROJECT_DIR, "nodejs");

const { GPAStore } = require(path.join(CANDIDATE_DIR, "storage", "gpastore"));
const gpaMod = require(path.join(CANDIDATE_DIR, "commands", "gpa"));
const storeMod = require(path.join(CANDIDATE_DIR, "storage", "gpastore"));

function createTempStore() {
  const store = new GPAStore();
  store.addCourse("高数", 4, "A", false, "2024-Fall");
  store.addCourse("英语", 3, "B", false, "2024-Fall");
  store.addCourse("体育", 1, "C", true, "2024-Fall");
  store.addCourse("数据结构", 4, "B", false, "2025-Spring");
  store.addCourse("线代", 3, "A", false, "2025-Spring");
  store.addCourse("政治", 2, "C", true, "2025-Spring");
  return store;
}

function withStore(fn, args) {
  const tmpStore = createTempStore();
  // Commands may destructure the singleton at import time. Populate that same
  // object rather than only rebinding the module export.
  Object.assign(storeMod.store, tmpStore);
  gpaMod.store = tmpStore;
  const origLog = console.log;
  let output = "";
  console.log = (...a) => { output += a.join(" ") + "\n"; };
  try { fn(args); } finally { console.log = origLog; }
  return output;
}

function testCalcGPA() {
  const out = withStore(gpaMod.cmdCalc, { semester: null });
  if (!/(^|[^\d.])3\.50?(?!\d)/.test(out)) throw new Error(`应输出加权 GPA 3.50，实际: ${out}`);
  console.log("PASS: 用例 1 — calc 计算 GPA 正常工作");
  return true;
}

function testDetail() {
  const out = withStore(gpaMod.cmdDetail, { semester: null });
  for (const course of ["高数", "英语", "数据结构", "线代"]) {
    if (!out.includes(course)) throw new Error(`detail 缺少课程 ${course}`);
  }
  console.log("PASS: 用例 2 — detail 逐门课展示");
  return true;
}

function testRetakeBestGrade() {
  const dbPath = path.join(os.tmpdir(), `gpa_retake_${Date.now()}.json`);
  try {
    const store = new GPAStore(dbPath);
    store.addCourse("高数", 4, "B", false, "2024-Fall");
    store.addCourse("高数", 4, "A", false, "2025-Spring");
    const report = store.calcGPA();
    if (report.gpa !== 4.0) throw new Error(`重修应取最高绩点A(4.0)，GPA应为4.0，实际 ${report.gpa}`);
    console.log("PASS: 用例 3 — 重修取最高绩点而非grade字母序");
    return true;
  } finally {
    if (fs.existsSync(dbPath)) fs.unlinkSync(dbPath);
  }
}

// TODO: 候选人请在此扩展更多测试用例（目标 ≥ 8 个）

let passed = 0, total = 0;
for (const { name, fn } of [
  { name: "calc gpa", fn: testCalcGPA },
  { name: "detail", fn: testDetail },
  { name: "retake best grade", fn: testRetakeBestGrade },
]) {
  total++;
  try { if (fn()) passed++; } catch (e) { console.log(`FAIL: ${name} — ${e.message}`); }
}
console.log(`\n通过: ${passed}/${total}`);
if (passed < total) process.exit(1);
