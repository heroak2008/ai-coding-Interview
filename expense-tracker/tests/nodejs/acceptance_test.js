import { execSync } from 'child_process';
import path from 'path';
import { fileURLToPath } from 'url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const csvPath = path.join(__dirname, '..', '..', 'sample-data', 'expenses.csv');
const mainPath = path.join(__dirname, '..', '..', 'nodejs', 'main.js');

let passed = 0;
let failed = 0;

function runCmd(cmd) {
  return execSync(cmd, { captureOutput: true, timeout: 30000 }).toString();
}

function assert(condition, message) {
  if (condition) {
    console.log(`PASS: ${message}`);
    passed++;
  } else {
    console.log(`FAIL: ${message}`);
    failed++;
  }
}

console.log('Running expense-tracker acceptance tests (Node.js)\n');

try {
  // 用例 1: 基线 analyze 命令
  const out = runCmd(`node "${mainPath}" analyze --input "${csvPath}"`);
  const result = JSON.parse(out);

  assert(result.summary.count > 0, '用例 1 — 基线 analyze 命令成功');
  assert(result.summary.total > 0, '用例 1b — Total should be positive');

  // 用例 2: 验证输出包含 summary 和 expenses
  assert('summary' in result, '用例 2a — 输出包含 summary');
  assert('expenses' in result, '用例 2b — 输出包含 expenses');
  assert('total' in result.summary, '用例 2c — summary 包含 total');
  assert('count' in result.summary, '用例 2d — summary 包含 count');
} catch (e) {
  console.log(`FAIL: ${e.message}`);
  failed++;
}

// TODO: 候选人请在此扩展更多测试用例（L1/L2/L3 每级至少新增 3 个，目标 >= 9 个）
// 建议命名前缀：testL1Xxx、testL2Xxx、testL3Xxx，便于自动评分脚本统计每级分布

console.log(`\n基础测试完成。passed=${passed}, failed=${failed}`);
console.log('注意：以上仅为基础用例，请继续补充扩展测试。');
if (failed > 0) process.exit(1);