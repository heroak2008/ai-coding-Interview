/**
 * git-analyzer tests (Node.js)
 *
 * 在确定性夹具 git 仓库（createTempRepo）中运行 CLI 命令并逐字段验证输出。
 * 候选人需要将测试从 7 个扩展到 12+ 个。
 */

const { execSync, spawnSync } = require("child_process");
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
 * 确定性夹具：创建固定提交历史的临时 git 仓库。
 *
 * 通过固定脚本（依序执行 git init/config/add/commit/merge）生成
 * 8 个提交、7 个被跟踪文件。作者名/邮箱、GIT_AUTHOR_DATE /
 * GIT_COMMITTER_DATE、文件名与提交消息全部固定，统计输出可逐字段断言：
 *
 *   2025-03-01  Alice  Add module_0.py   (src/module_0.py)
 *   2025-03-03  Alice  Add module_1.py   (src/module_1.py)
 *   2025-03-05  Alice  Add module_2.py   (src/module_2.py)
 *   2025-03-07  Bob    Add doc_0.md      (docs/doc_0.md)
 *   2025-03-09  Bob    Add doc_1.md      (docs/doc_1.md)   <- 分叉点
 *   2025-03-11  Carol  Add notes.md      (notes.md，feature/notes 分支)
 *   2025-03-13  Bob    Add doc_2.md      (docs/doc_2.md，主分支)
 *   2025-03-15  Alice  Merge branch 'feature/notes'  (--no-ff merge 提交)
 *
 * 期望统计：总提交（含 merge）8；作者提交数（不含 merge）Alice 3 / Bob 3 / Carol 1；
 * 作者 3 / 文件 7。提交日期全落在奇数日，验收时间窗边界（偶数日）当天无提交，
 * 规避 git approxidate 对纯日期补全"当前时刻"导致的非确定性。
 * merge 由 Alice 创建——作者提交数若把 merge 计入，Alice 会由 3 变为 4。
 */
function createTempRepo() {
  const tmpdir = fs.mkdtempSync(path.join(os.tmpdir(), "git_analyzer_test_"));
  process.chdir(tmpdir);

  function git(args, date) {
    const env = { ...process.env };
    if (date) {
      env.GIT_AUTHOR_DATE = date;
      env.GIT_COMMITTER_DATE = date;
    }
    const r = spawnSync("git", args, { cwd: tmpdir, stdio: "pipe", env });
    if (r.status !== 0) {
      throw new Error(`git ${args.join(" ")} failed: ${r.stderr}`);
    }
  }

  function commit(name, email, rel, message, date) {
    git(["config", "user.name", name]);
    git(["config", "user.email", email]);
    const full = path.join(tmpdir, rel);
    fs.mkdirSync(path.dirname(full), { recursive: true });
    fs.writeFileSync(full, `# ${message}\n`, "utf-8");
    git(["add", "."]);
    git(["commit", "-m", message], date);
  }

  git(["init"]);
  // 关闭全局配置可能引入的非确定性（签名、自定义 hooks）
  git(["config", "commit.gpgsign", "false"]);
  git(["config", "core.hooksPath", ".git/hooks"]);
  // 默认分支名因 git 版本/全局配置而异，动态探测后回切
  const mainBranch = spawnSync(
    "git", ["symbolic-ref", "--short", "HEAD"],
    { cwd: tmpdir, stdio: "pipe", encoding: "utf-8" }
  ).stdout.trim();

  commit("Alice", "alice@example.com", "src/module_0.py", "Add module_0.py", "2025-03-01T10:00:00");
  commit("Alice", "alice@example.com", "src/module_1.py", "Add module_1.py", "2025-03-03T10:00:00");
  commit("Alice", "alice@example.com", "src/module_2.py", "Add module_2.py", "2025-03-05T10:00:00");
  commit("Bob", "bob@example.com", "docs/doc_0.md", "Add doc_0.md", "2025-03-07T10:00:00");
  commit("Bob", "bob@example.com", "docs/doc_1.md", "Add doc_1.md", "2025-03-09T10:00:00");
  git(["checkout", "-b", "feature/notes"]);
  commit("Carol", "carol@example.com", "notes.md", "Add notes.md", "2025-03-11T10:00:00");
  git(["checkout", mainBranch]);
  commit("Bob", "bob@example.com", "docs/doc_2.md", "Add doc_2.md", "2025-03-13T10:00:00");
  git(["config", "user.name", "Alice"]);
  git(["config", "user.email", "alice@example.com"]);
  git(
    ["merge", "--no-ff", "feature/notes", "-m", "Merge branch 'feature/notes'"],
    "2025-03-15T10:00:00"
  );

  return {
    tmpdir,
    expected: {
      totalCommits: 8,          // 含 merge
      totalCommitsNoMerge: 7,
      totalAuthors: 3,
      totalFiles: 7,
      aliceCommits: 3,          // 不含 merge 提交
      bobCommits: 3,
      carolCommits: 1,
    },
  };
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
  const repo = createTempRepo();
  try {
    const result = runAnalyzer("summary", repo.tmpdir);
    if (result.exitCode !== 0) {
      throw new Error(`summary 应返回 0，实际 ${result.exitCode}`);
    }
    if (result.stdout.includes("No commits found")) {
      throw new Error("有提交的仓库不应输出 no commits");
    }
    // 夹具仓库固定为 8 个提交（含 1 个 merge）、3 位作者、7 个文件
    if (!result.stdout.includes("8")) {
      throw new Error(
        `总提交数应为 8（夹具含 1 个 merge 提交），实际输出: ${result.stdout.trim()}`
      );
    }
    if (!result.stdout.includes("3")) {
      throw new Error(`作者数应为 3，实际输出: ${result.stdout.trim()}`);
    }
    console.log("PASS: 用例 1 — summary 输出固定仓库的确定性统计值");
    return true;
  } finally {
    cleanupTempRepo(repo.tmpdir, originalCwd);
  }
}

// ============================================================
// 用例 2: authors 命令显示三位作者
// ============================================================
function testAuthors() {
  const originalCwd = process.cwd();
  const repo = createTempRepo();
  try {
    const result = runAnalyzer("authors", repo.tmpdir);
    if (result.exitCode !== 0) {
      throw new Error(`authors 应返回 0，实际 ${result.exitCode}`);
    }
    if (!result.stdout.includes("Alice")) {
      throw new Error("应包含 Alice");
    }
    if (!result.stdout.includes("Bob")) {
      throw new Error("应包含 Bob");
    }
    if (!result.stdout.includes("Carol")) {
      throw new Error("应包含 Carol");
    }
    console.log("PASS: 用例 2 — authors 命令显示三位作者");
    return true;
  } finally {
    cleanupTempRepo(repo.tmpdir, originalCwd);
  }
}

// ============================================================
// 用例 3: authors 作者提交数不得把 merge 提交计入（暴露用例）
// ============================================================
function testAuthorsMergeNotDoubleCounted() {
  const originalCwd = process.cwd();
  const repo = createTempRepo();
  try {
    const result = runAnalyzer("authors", repo.tmpdir);
    if (result.exitCode !== 0) {
      throw new Error(`authors 应返回 0，实际 ${result.exitCode}`);
    }
    const aliceLines = result.stdout.trim().split("\n")
      .filter(l => l.includes("Alice"));
    if (aliceLines.length === 0) {
      throw new Error(
        `authors 输出应包含 Alice 行，实际输出: ${JSON.stringify(result.stdout.trim())}`
      );
    }
    for (const line of aliceLines) {
      // Alice 行提交数应为 3；merge 被误计时显示 4
      const m = line.match(/\d+/);
      if (!m) {
        throw new Error(`Alice 行应包含提交数，实际: ${JSON.stringify(line)}`);
      }
      const count = parseInt(m[0], 10);
      if (count !== repo.expected.aliceCommits) {
        throw new Error(
          `Alice 提交数应为 ${repo.expected.aliceCommits}（夹具共 7 个非 merge ` +
          `提交：Alice 3 / Bob 3 / Carol 1），实际显示 ${count}` +
          "（merge 提交被计入作者提交数时 Alice 会 +1 变为 4，" +
          "请检查存储层 getAuthors 的 shortlog 统计是否应加 --no-merges）"
        );
      }
    }
    console.log("PASS: 用例 3 — 作者提交数统计不含 merge 提交（Alice=3, Bob=3, Carol=1）");
    return true;
  } finally {
    cleanupTempRepo(repo.tmpdir, originalCwd);
  }
}


// ============================================================
// 用例 4: commits --author Alice 只显示 Alice 的提交
// ============================================================
function testCommitsFilterAuthor() {
  const originalCwd = process.cwd();
  const repo = createTempRepo();
  try {
    const result = runAnalyzer("commits --author Alice --limit 50", repo.tmpdir);
    if (result.exitCode !== 0) {
      throw new Error(`commits 应返回 0，实际 ${result.exitCode}`);
    }
    if (!result.stdout.includes("Alice")) {
      throw new Error("应包含 Alice");
    }
    if (result.stdout.includes("Bob")) {
      throw new Error("不应包含 Bob");
    }
    if (result.stdout.includes("Carol")) {
      throw new Error("不应包含 Carol");
    }
    console.log("PASS: 用例 4 — commits --author Alice 只显示 Alice 的提交");
    return true;
  } finally {
    cleanupTempRepo(repo.tmpdir, originalCwd);
  }
}

// ============================================================
// 用例 5: commits --since/--until 时间窗过滤
// ============================================================
function testCommitsTimeWindow() {
  const originalCwd = process.cwd();
  const repo = createTempRepo();
  try {
    const result = runAnalyzer(
      "commits --since 2025-03-06 --until 2025-03-12 --limit 50",
      repo.tmpdir
    );
    if (result.exitCode !== 0) {
      throw new Error(`commits 应返回 0，实际 ${result.exitCode}`);
    }
    if (!result.stdout.includes("Add doc_1.md")) {
      throw new Error(
        `时间窗内应包含 Add doc_1.md (2025-03-09)，实际输出: ${result.stdout.trim()}`
      );
    }
    if (!result.stdout.includes("Add notes.md")) {
      throw new Error(
        `时间窗内应包含 Add notes.md (2025-03-11)，实际输出: ${result.stdout.trim()}`
      );
    }
    if (result.stdout.includes("Add module_2.py")) {
      throw new Error("Add module_2.py (2025-03-05) 早于 --since 2025-03-06，不应出现");
    }
    if (result.stdout.includes("Add doc_2.md")) {
      throw new Error("Add doc_2.md (2025-03-13) 晚于 --until 2025-03-12，不应出现");
    }
    if (result.stdout.includes("Merge")) {
      throw new Error("merge 提交 (2025-03-15) 晚于 --until 2025-03-12，不应出现");
    }
    console.log("PASS: 用例 5 — commits --since/--until 按日期范围过滤提交");
    return true;
  } finally {
    cleanupTempRepo(repo.tmpdir, originalCwd);
  }
}

// ============================================================
// 用例 6: --format json 机器可读输出
// ============================================================
function testFormatJson() {
  const originalCwd = process.cwd();
  const repo = createTempRepo();
  try {
    const result = runAnalyzer("authors --format json", repo.tmpdir);
    if (result.exitCode !== 0) {
      throw new Error(`authors --format json 应返回 0，实际 ${result.exitCode}`);
    }
    let data;
    try {
      data = JSON.parse(result.stdout);
    } catch (e) {
      throw new Error(
        `--format json 输出应为合法 JSON，解析失败: ${e.message}；` +
        `实际输出: ${JSON.stringify(result.stdout.slice(0, 400))}`
      );
    }
    if (!Array.isArray(data)) {
      throw new Error(`authors JSON 应为数组，实际类型 ${typeof data}`);
    }
    if (data.length !== 3) {
      throw new Error(`应输出 3 位作者，实际 ${data.length} 位`);
    }
    const byName = {};
    for (const item of data) {
      if (!("name" in item)) {
        throw new Error(`作者对象应含 name 字段，实际: ${JSON.stringify(item)}`);
      }
      byName[item.name] = item;
    }
    const expectedCounts = {
      Alice: repo.expected.aliceCommits,
      Bob: repo.expected.bobCommits,
      Carol: repo.expected.carolCommits,
    };
    for (const [name, expected] of Object.entries(expectedCounts)) {
      if (!(name in byName)) {
        throw new Error(`应包含作者 ${name}，实际: ${Object.keys(byName).sort()}`);
      }
      const key = ["commit_count", "commits", "commitCount"].find(
        k => k in byName[name]
      );
      if (!key) {
        throw new Error(
          `${name} 的 JSON 应含 commit_count 字段，实际: ${JSON.stringify(byName[name])}`
        );
      }
      const actual = byName[name][key];
      if (actual !== expected) {
        throw new Error(`${name} 提交数应为 ${expected}（不含 merge），实际 ${actual}`);
      }
    }
    console.log("PASS: 用例 6 — authors --format json 输出结构化数据");
    return true;
  } finally {
    cleanupTempRepo(repo.tmpdir, originalCwd);
  }
}

// ============================================================
// 用例 7: 非法 --sort 值退出码为 2
// ============================================================
function testInvalidSortExitCode() {
  const originalCwd = process.cwd();
  const repo = createTempRepo();
  try {
    const result = runAnalyzer("authors --sort invalid_sort_value", repo.tmpdir);
    if (result.exitCode !== 2) {
      throw new Error(`非法 sort 应返回退出码 2，实际 ${result.exitCode}`);
    }
    console.log("PASS: 用例 7 — 非法 --sort 值退出码为 2");
    return true;
  } finally {
    cleanupTempRepo(repo.tmpdir, originalCwd);
  }
}

// TODO: 候选人请在此扩展更多测试用例（目标 ≥ 12 个）


function run() {
  console.log("Running acceptance tests for git-analyzer (Node.js)\n");

  const tests = [
    { name: "summary", fn: testSummary },
    { name: "authors", fn: testAuthors },
    { name: "authors merge count", fn: testAuthorsMergeNotDoubleCounted },
    { name: "commits filter", fn: testCommitsFilterAuthor },
    { name: "commits time window", fn: testCommitsTimeWindow },
    { name: "format json", fn: testFormatJson },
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
