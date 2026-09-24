/**
 * 测试辅助工具
 *
 * 提供临时 git 仓库创建函数，用于测试各个命令的输出。
 */

const { spawnSync } = require("child_process");
const fs = require("fs");
const os = require("os");
const path = require("path");

class TempRepo {
  /**
   * 通过固定脚本（git init/config/add/commit/merge）生成确定性历史：
   * 8 个提交、7 个文件、3 位作者（Alice 3 / Bob 3 / Carol 1，
   * 另有 1 个由 Alice 创建的 --no-ff merge 提交，共 8 个提交）。
   *
   *   2025-03-01  Alice  Add module_0.py   (src/module_0.py)
   *   2025-03-03  Alice  Add module_1.py   (src/module_1.py)
   *   2025-03-05  Alice  Add module_2.py   (src/module_2.py)
   *   2025-03-07  Bob    Add doc_0.md      (docs/doc_0.md)
   *   2025-03-09  Bob    Add doc_1.md      (docs/doc_1.md)   <- 分叉点
   *   2025-03-11  Carol  Add notes.md      (notes.md，feature/notes 分支)
   *   2025-03-13  Bob    Add doc_2.md      (docs/doc_2.md，主分支)
   *   2025-03-15  Alice  Merge branch 'feature/notes'  (--no-ff merge 提交)
   */
  constructor() {
    /** @type {string} */
    this.tmpdir = fs.mkdtempSync(path.join(os.tmpdir(), "git_analyzer_test_"));
    /** @type {string} */
    this.originalCwd = process.cwd();
    this.expected = {
      totalCommits: 8,          // 含 merge 提交
      totalCommitsNoMerge: 7,
      totalAuthors: 3,
      totalFiles: 7,
      aliceCommits: 3,          // 不含 merge 提交
      bobCommits: 3,
      carolCommits: 1,
    };
  }

  /** 在临时仓库内执行 git 命令；给定 date 时固定作者/提交者时间戳。 */
  git(args, date) {
    const env = { ...process.env };
    if (date) {
      // --date 只设 author date；git log --since/--until 按 committer date
      // 过滤，必须同时设置 GIT_COMMITTER_DATE，否则日期过滤测试行为不可预期
      env.GIT_AUTHOR_DATE = date;
      env.GIT_COMMITTER_DATE = date;
    }
    const r = spawnSync("git", args, { cwd: this.tmpdir, stdio: "pipe", env });
    if (r.status !== 0) {
      throw new Error(`git ${args.join(" ")} failed: ${r.stderr}`);
    }
  }

  /** 以固定作者与时间戳创建一个提交。 */
  commit(name, email, rel, message, date) {
    this.git(["config", "user.name", name]);
    this.git(["config", "user.email", email]);
    const full = path.join(this.tmpdir, rel);
    fs.mkdirSync(path.dirname(full), { recursive: true });
    fs.writeFileSync(full, `# ${message}\n`, "utf-8");
    this.git(["add", "."]);
    this.git(["commit", "-m", message], date);
  }

  /** 进入临时仓库并初始化 git 历史 */
  setup() {
    process.chdir(this.tmpdir);

    this.git(["init"]);
    this.git(["config", "commit.gpgsign", "false"]);
    // 默认分支名因 git 版本/全局配置而异，动态探测后回切
    this.mainBranch = spawnSync(
      "git", ["symbolic-ref", "--short", "HEAD"],
      { cwd: this.tmpdir, stdio: "pipe", encoding: "utf-8" }
    ).stdout.trim();

    // Alice: 3 commits on 3 files
    this.commit("Alice", "alice@example.com", "src/module_0.py", "Add module_0.py", "2025-03-01T10:00:00");
    this.commit("Alice", "alice@example.com", "src/module_1.py", "Add module_1.py", "2025-03-03T10:00:00");
    this.commit("Alice", "alice@example.com", "src/module_2.py", "Add module_2.py", "2025-03-05T10:00:00");
    // Bob: 2 commits on 2 files
    this.commit("Bob", "bob@example.com", "docs/doc_0.md", "Add doc_0.md", "2025-03-07T10:00:00");
    this.commit("Bob", "bob@example.com", "docs/doc_1.md", "Add doc_1.md", "2025-03-09T10:00:00");
    // feature branch: Carol 1 commit
    this.git(["checkout", "-b", "feature/notes"]);
    this.commit("Carol", "carol@example.com", "notes.md", "Add notes.md", "2025-03-11T10:00:00");
    // main branch: Bob 1 more commit, then Alice merges --no-ff
    this.git(["checkout", this.mainBranch]);
    this.commit("Bob", "bob@example.com", "docs/doc_2.md", "Add doc_2.md", "2025-03-13T10:00:00");
    this.git(["config", "user.name", "Alice"]);
    this.git(["config", "user.email", "alice@example.com"]);
    this.git(
      ["merge", "--no-ff", "feature/notes", "-m", "Merge branch 'feature/notes'"],
      "2025-03-15T10:00:00"
    );

    return this;
  }

  /** 恢复到原始工作目录并清理临时文件 */
  teardown() {
    process.chdir(this.originalCwd);
    fs.rmSync(this.tmpdir, { recursive: true, force: true });
  }
}

module.exports = { TempRepo };
