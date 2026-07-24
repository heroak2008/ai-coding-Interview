const { execSync } = require("child_process");
const path = require("path");
const fs = require("fs");

const INDEX_JS = path.join(path.resolve(__dirname, "..", ".."), "nodejs", "index.js");

function runCli(args) {
  try {
    const result = execSync(`node "${INDEX_JS}" ${args}`, { stdio: "pipe", encoding: "utf-8" });
    return { exitCode: 0, stdout: result, stderr: "" };
  } catch (e) {
    return { exitCode: e.status || 1, stdout: e.stdout || "", stderr: e.stderr || "" };
  }
}

function testParse() {
  const samplePath = path.join(__dirname, "sample.txt");
  fs.writeFileSync(samplePath, "作业1 截止 2025-03-15\n考试 2025-04-01 30%\n", "utf-8");
  const result = runCli(`parse --file "${samplePath}" --course 测试`);
  if (result.exitCode !== 0) throw new Error(`parse 应返回 0，实际 ${result.exitCode}`);
  console.log("PASS: 用例 1 — parse 解析大纲");
  return true;
}

function testCalendar() {
  const result = runCli("calendar");
  if (result.exitCode !== 0) throw new Error(`calendar 应返回 0，实际 ${result.exitCode}`);
  console.log("PASS: 用例 2 — calendar 日历视图");
  return true;
}

function testConflict() {
  const result = runCli("conflict");
  if (result.exitCode !== 0) throw new Error(`conflict 应返回 0，实际 ${result.exitCode}`);
  console.log("PASS: 用例 3 — conflict 冲突检测");
  return true;
}

function testExportJson() {
  const result = runCli("export --format json");
  if (result.exitCode !== 0) throw new Error(`export 应返回 0，实际 ${result.exitCode}`);
  console.log("PASS: 用例 4 — export JSON");
  return true;
}


// TODO: 候选人请在此扩展更多测试用例（目标 ≥ 8 个）

let passed = 0, total = 0;
for (const { name, fn } of [
  { name: "parse", fn: testParse },
  { name: "calendar", fn: testCalendar },
  { name: "conflict", fn: testConflict },
  { name: "export json", fn: testExportJson },
]) {
  total++;
  try { if (fn()) passed++; } catch (e) { console.log(`FAIL: ${name} — ${e.message}`); }
}
console.log(`\n通过: ${passed}/${total}`);
if (passed < total) process.exit(1);