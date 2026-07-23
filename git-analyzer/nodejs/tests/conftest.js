/**
 * 测试辅助工具
 *
 * 提供临时 git 仓库创建函数，用于测试各个命令的输出。
 */

const { execSync } = require("child_process");
const fs = require("fs");
const os = require("os");
const path = require("path");

class TempRepo {
  /**
   * 创建临时 git 仓库，包含 5 个提交（Alice 3 个, Bob 2 个）。
   */
  constructor() {
    this.tmpdir = fs.mkdtempSync(path.join(os.tmpdir(), "git_analyzer_test_"));
    this.originalCwd = process.cwd();
    this.expected = {
      totalCommits: 5,
      totalAuthors: 2,
      totalFiles: 5,
      aliceCommits: 3,
      bobCommits: 2,
    };
  }

  /** 进入临时仓库并初始化 git 历史 */
  setup() {
    process.chdir(this.tmpdir);

    execSync("git init", { stdio: "pipe" });
    execSync('git config user.name "Alice"', { stdio: "pipe" });
    execSync('git config user.email "alice@example.com"', { stdio: "pipe" });

    // Alice: 3 commits on 3 files
    for (let i = 0; i < 3; i++) {
      const dir = path.join(this.tmpdir, "src");
      fs.mkdirSync(dir, { recursive: true });
      fs.writeFileSync(
        path.join(dir, `module_${i}.py`),
        `# Module ${i}\nprint('hello')\n`
      );
      execSync("git add .", { stdio: "pipe" });
      // --date 只设 author date；git log --since/--until 按 committer date
      // 过滤，必须同时设置 GIT_COMMITTER_DATE，否则日期过滤测试行为不可预期
      const date = `2025-03-0${i + 1}T10:00:00`;
      execSync(
        `git commit -m "Add module_${i}.py" --date "${date}"`,
        { stdio: "pipe", env: { ...process.env, GIT_COMMITTER_DATE: date } }
      );
    }

    // Bob: 2 commits on 2 files
    execSync('git config user.name "Bob"', { stdio: "pipe" });
    execSync('git config user.email "bob@example.com"', { stdio: "pipe" });
    for (let i = 0; i < 2; i++) {
      const dir = path.join(this.tmpdir, "docs");
      fs.mkdirSync(dir, { recursive: true });
      fs.writeFileSync(
        path.join(dir, `doc_${i}.md`),
        `# Doc ${i}\nContent here\n`
      );
      execSync("git add .", { stdio: "pipe" });
      const date = `2025-03-0${i + 4}T10:00:00`;
      execSync(
        `git commit -m "Add doc_${i}.md" --date "${date}"`,
        { stdio: "pipe", env: { ...process.env, GIT_COMMITTER_DATE: date } }
      );
    }

    return this;
  }

  /** 恢复到原始工作目录并清理临时文件 */
  teardown() {
    process.chdir(this.originalCwd);
    fs.rmSync(this.tmpdir, { recursive: true, force: true });
  }
}

module.exports = { TempRepo };
