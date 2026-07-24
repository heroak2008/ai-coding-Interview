const { execSync } = require("child_process");
const path = require("path");

const PROJECT_DIR = path.resolve(__dirname, "..", "..");
const INDEX_JS = path.join(PROJECT_DIR, "nodejs", "index.js");

function runCli(args) {
  try {
    const result = execSync(`node "${INDEX_JS}" ${args}`, { stdio: "pipe", encoding: "utf-8" });
    return { exitCode: 0, stdout: result, stderr: "" };
  } catch (e) {
    return { exitCode: e.status || 1, stdout: e.stdout || "", stderr: e.stderr || "" };
  }
}

function testCalcGPA() {
  const result = runCli("calc");
  if (result.exitCode !== 0) throw new Error(`calc 应返回 0，实际 ${result.exitCode}`);
  console.log("PASS: 用例 1 — calc 计算 GPA 正常工作");
  return true;
}

function testDetail() {
  const result = runCli("detail");
  if (result.exitCode !== 0) throw new Error(`detail 应返回 0，实际 ${result.exitCode}`);
  console.log("PASS: 用例 2 — detail 逐门课展示");
  return true;
}

function testPredict() {
  const result = runCli('predict --plan "OS:4:A"');
  if (result.exitCode !== 0) throw new Error(`predict 应返回 0，实际 ${result.exitCode}`);
  console.log("PASS: 用例 3 — predict 预测 GPA");
  return true;
}

function testInvalidGrade() {
  const result = runCli('predict --plan "OS:4:Z"');
  if (result.exitCode === 0) throw new Error("非法成绩应返回非零退出码");

  console.log("PASS: 用例 4 — 非法成绩返回非零退出码");
  return true;
}

// TODO: 候选人请在此扩展更多测试用例（目标 ≥ 8 个）

let passed = 0, total = 0;
for (const { name, fn } of [
  { name: "calc gpa", fn: testCalcGPA },
  { name: "detail", fn: testDetail },
  { name: "predict", fn: testPredict },
  { name: "invalid grade", fn: testInvalidGrade },
]) {
  total++;
  try { if (fn()) passed++; } catch (e) { console.log(`FAIL: ${name} — ${e.message}`); }
}
console.log(`\n通过: ${passed}/${total}`);
if (passed < total) process.exit(1);