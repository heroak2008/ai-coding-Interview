const { execSync } = require("child_process");
const path = require("path");

const INDEX_JS = path.join(path.resolve(__dirname, "..", ".."), "nodejs", "index.js");

function runCli(args) {
  try {
    const result = execSync(`node "${INDEX_JS}" ${args}`, { stdio: "pipe", encoding: "utf-8" });
    return { exitCode: 0, stdout: result, stderr: "" };
  } catch (e) {
    return { exitCode: e.status || 1, stdout: e.stdout || "", stderr: e.stderr || "" };
  }
}

function testCheckNoConflict() {
  const result = runCli("check --date 2025-12-01 --start 08:00 --end 09:00");
  if (result.exitCode !== 0) throw new Error(`check 应返回 0，实际 ${result.exitCode}`);
  console.log("PASS: 用例 1 — check 无冲突");
  return true;
}

function testAddSchedule() {
  const result = runCli('add --title "测试" --date 2025-12-01 --start 08:00 --end 09:00');
  if (result.exitCode !== 0) throw new Error(`add 应返回 0，实际 ${result.exitCode}`);
  console.log("PASS: 用例 2 — add 添加日程");
  return true;
}

function testFreeSlots() {
  const result = runCli("free --date 2025-12-01");
  if (result.exitCode !== 0) throw new Error(`free 应返回 0，实际 ${result.exitCode}`);
  console.log("PASS: 用例 3 — free 查找空闲时段");
  return true;
}

function testInvalidDate() {
  const result = runCli('add --title "测试" --date 2025-13-45 --start 08:00 --end 09:00');
  if (result.exitCode === 0) throw new Error("非法日期应返回非零退出码");
  console.log("PASS: 用例 4 — 非法日期格式返回非零退出码");
  return true;
}

// TODO: 候选人请在此扩展更多测试用例（目标 ≥ 8 个）

let passed = 0, total = 0;
for (const { name, fn } of [
  { name: "check no conflict", fn: testCheckNoConflict },
  { name: "add schedule", fn: testAddSchedule },
  { name: "free slots", fn: testFreeSlots },
  { name: "invalid date", fn: testInvalidDate },
]) {
  total++;
  try { if (fn()) passed++; } catch (e) { console.log(`FAIL: ${name} — ${e.message}`); }
}
console.log(`\n通过: ${passed}/${total}`);
if (passed < total) process.exit(1);