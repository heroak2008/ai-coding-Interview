/**
 * git-analyzer tests (Node.js)
 *
 * 在临时 git 仓库中运行 CLI 命令并验证输出。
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
 * 在指定工作目录运行 git-analyzer CLI。
 */
function runAnalyzer(args, cwd) {
  try {
    const result = execSync(`node "${INDEX_JS}" ${args}`, {
      cwd,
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
 * 创建包含 5 个提交的临时 git 仓库（Alice 3, Bob 2）。
 */
function createTempRepo() {
  const tmpdir = fs.mkdtempSync(path.join(os.tmpdir(), "git_analyzer_test_"));
  process.chdir(tmpdir);

  execSync("git init", { stdio: "pipe" });
  execSync('git config user.name "Alice"', { stdio: "pipe" });
  execSync('git config user.email "alice@example.com"', { stdio: "pipe" });

  for (let i = 0; i < 3; i++) {
    const dir = path.join(tmpdir, "src");
    fs.mkdirSync(dir, { recursive: true });
    fs.writeFileSync(path.join(dir, `module_${i}.py`), `# Module ${i}\nprint('hello')\n`);
    execSync("git add .", { stdio: "pipe" });
    execSync(`git commit -m "Add module_${i}.py" --date "2025-03-0${i + 1}T10:00:00"`, { stdio: "pipe" });
  }

  execSync('git config user.name "Bob"', { stdio: "pipe" });
  execSync('git config user.email "bob@example.com"', { stdio: "pipe" });
  for (let i = 0; i < 2; i++) {
    const dir = path.join(tmpdir, "docs");
    fs.mkdirSync(dir, { recursive: true });
    fs.writeFileSync(path.join(dir, `doc_${i}.md`), `# Doc ${i}\nContent here\n`);
    execSync("git add .", { stdio: "pipe" });
    execSync(`git commit -m "Add doc_${i}.md" --date "2025-03-0${i + 4}T10:00:00"`, { stdio: "pipe" });
  }

  return tmpdir;
}

function cleanupTempRepo(tmpdir, originalCwd) {
  process.chdir(originalCwd);
  fs.rmSync(tmpdir, { recursive: true, force: true });
}

// ============================================================
// 用例 1: summary 命令正常工作
// ============================================================
function testSummary() {
  const originalCwd = process.cwd();
  const tmpdir = createTempRepo();
  try {
    const result = runAnalyzer("summary", tmpdir);
    if (result.exitCode !== 0) {
      throw new Error(`summary 应返回 0，实际 ${result.exitCode}`);
    }
    if (result.stdout.includes("No commits found")) {
      throw new Error("有提交的仓库不应输出 no commits");
    }
    console.log("PASS: 用例 1 — summary 命令正常工作");
    return true;
  } finally {
    cleanupTempRepo(tmpdir, originalCwd);
  }
}

// ============================================================
// 用例 2: authors 命令显示两位作者
// ============================================================
function testAuthors() {
  const originalCwd = process.cwd();
  const tmpdir = createTempRepo();
  try {
    const result = runAnalyzer("authors", tmpdir);
    if (result.exitCode !== 0) {
      throw new Error(`authors 应返回 0，实际 ${result.exitCode}`);
    }
    if (!result.stdout.includes("Alice")) {
      throw new Error("应包含 Alice");
    }
    if (!result.stdout.includes("Bob")) {
      throw new Error("应包含 Bob");
    }
    console.log("PASS: 用例 2 — authors 命令显示两位作者");
    return true;
  } finally {
    cleanupTempRepo(tmpdir, originalCwd);
  }
}

// ============================================================
// 用例 3: commits --author Alice 只显示 Alice 的提交
// ============================================================
function testCommitsFilterAuthor() {
  const originalCwd = process.cwd();
  const tmpdir = createTempRepo();
  try {
    const result = runAnalyzer("commits --author Alice", tmpdir);
    if (result.exitCode !== 0) {
      throw new Error(`commits 应返回 0，实际 ${result.exitCode}`);
    }
    if (!result.stdout.includes("Alice")) {
      throw new Error("应包含 Alice");
    }
    if (result.stdout.includes("Bob")) {
      throw new Error("不应包含 Bob");
    }
    console.log("PASS: 用例 3 — commits --author Alice 只显示 Alice 的提交");
    return true;
  } finally {
    cleanupTempRepo(tmpdir, originalCwd);
  }
}

// ============================================================
// 用例 4: 非法 --sort 值退出码非零
// ============================================================
function testInvalidSortExitCode() {
  const originalCwd = process.cwd();
  const tmpdir = createTempRepo();
  try {
    const result = runAnalyzer("authors --sort invalid_sort_value", tmpdir);
    if (result.exitCode === 0) {
      throw new Error("非法 sort 应返回非零退出码");
    }
    console.log("PASS: 用例 4 — 非法 --sort 值退出码非零");
    return true;
  } finally {
    cleanupTempRepo(tmpdir, originalCwd);
  }
}

// ================================================================
// TODO: 候选人请在此扩展更多测试用例（目标 8+ 个）
//
// 建议补充：
// - 非 git 仓库运行命令返回非零退出码
// - summary 输出包含正确的仓库路径
// - authors --sort name 按字母序排列
// - authors 无作者时的处理（空仓库）
// - files 命令输出文件列表
// - files --limit 限制输出数量
// - files --sort name 按名称排序
// - commits --since/--until 日期过滤
// - commits 非法日期格式返回退出码 2
// - commits 无匹配结果时输出提示
// ================================================================


function run() {
  console.log("Running acceptance tests for git-analyzer (Node.js)\n");

  const tests = [
    { name: "summary", fn: testSummary },
    { name: "authors", fn: testAuthors },
    { name: "commits filter", fn: testCommitsFilterAuthor },
    { name: "invalid sort", fn: testInvalidSortExitCode },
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
