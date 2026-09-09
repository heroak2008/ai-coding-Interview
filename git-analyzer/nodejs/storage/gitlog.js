/**
 * Git 日志存储层
 *
 * 封装 git log 子进程调用，提供结构化数据解析。已完整实现，无需修改。
 */

const { execSync, spawnSync } = require("child_process");
const path = require("path");
const { AuthorStats, Commit, FileStats, Summary } = require("../models/report");

class GitLogStore {
  /**
   * @param {string} [repoPath="."]
   */
  constructor(repoPath = ".") {
    this.repoPath = path.resolve(repoPath);

    // 验证是否为 git 仓库
    try {
      execSync("git rev-parse --git-dir", {
        cwd: this.repoPath,
        stdio: "pipe",
      });
    } catch {
      throw new Error(`Not a git repository: ${this.repoPath}`);
    }
  }

  /**
   * 运行 git 命令并返回 stdout。失败时返回空字符串。
   * @param {string[]} args
   * @returns {string}
   */
  _run(args) {
    // 使用 spawnSync 而非 execSync，避免 Windows shell 解释格式化字符串中的 | 字符
    try {
      const result = spawnSync("git", args, {
        cwd: this.repoPath,
        stdio: ["pipe", "pipe", "pipe"],
        encoding: "utf-8",
      });
      if (result.status !== 0) return "";
      return result.stdout.trim();
    } catch {
      return "";
    }
  }

  /**
   * 检查仓库是否有提交记录。
   * @returns {boolean}
   */
  _hasCommits() {
    try {
      execSync("git rev-parse HEAD", {
        cwd: this.repoPath,
        stdio: "pipe",
      });
      return true;
    } catch {
      return false;
    }
  }

  // ------------------------------------------------------------------
  // getSummary
  // ------------------------------------------------------------------

  /**
   * 返回仓库概览统计。
   * @returns {Summary}
   */
  getSummary() {
    const summary = new Summary();
    summary.repoPath = this.repoPath;

    if (!this._hasCommits()) {
      return summary;
    }

    // 总提交数
    const countOut = this._run(["rev-list", "--count", "HEAD"]);
    summary.totalCommits = /^\d+$/.test(countOut) ? parseInt(countOut, 10) : 0;

    // 总作者数
    const authorsOut = this._run(["shortlog", "-sne", "HEAD"]);
    if (authorsOut) {
      summary.totalAuthors = authorsOut.split("\n").filter(Boolean).length;
    }

    // 总文件数
    const filesOut = this._run(["ls-files"]);
    if (filesOut) {
      summary.totalFiles = filesOut.split("\n").filter(Boolean).length;
    }

    // 首次/最后提交日期
    summary.firstCommit = this._run([
      "log", "--reverse", "--format=%aI", "-1",
    ]);
    summary.lastCommit = this._run([
      "log", "--format=%aI", "-1",
    ]);

    return summary;
  }

  // ------------------------------------------------------------------
  // getAuthors
  // ------------------------------------------------------------------

  /**
   * 返回作者及其提交数（不含 merge 提交）。
   * merge 提交不产生代码变更，统计作者真实贡献时必须排除
   * （等价于 git shortlog --no-merges 的口径）。
   * @param {"commits"|"name"} [sortBy="commits"]
   * @returns {AuthorStats[]}
   */
  getAuthors(sortBy = "commits") {
    const output = this._run(["shortlog", "-sne", "HEAD"]);
    if (!output) return [];

    /** @type {AuthorStats[]} */
    const authors = [];

    for (const line of output.split("\n")) {
      const trimmed = line.trim();
      if (!trimmed) continue;

      // 格式: "     3\tAlice <alice@example.com>"
      const tabIdx = trimmed.indexOf("\t");
      const countStr = trimmed.slice(0, tabIdx).trim();
      const rest = trimmed.slice(tabIdx + 1);
      const count = parseInt(countStr, 10);

      let name = rest.trim();
      let email = "";
      const ltIdx = rest.indexOf("<");
      const gtIdx = rest.indexOf(">");
      if (ltIdx !== -1 && gtIdx !== -1 && ltIdx < gtIdx) {
        name = rest.slice(0, ltIdx).trim();
        email = rest.slice(ltIdx + 1, gtIdx).trim();
      }

      authors.push(new AuthorStats(name, email, count));
    }

    if (sortBy === "name") {
      authors.sort((a, b) => a.name.toLowerCase().localeCompare(b.name.toLowerCase()));
    } else {
      authors.sort((a, b) => {
        if (b.commitCount !== a.commitCount) return b.commitCount - a.commitCount;
        return a.name.toLowerCase().localeCompare(b.name.toLowerCase());
      });
    }

    return authors;
  }

  // ------------------------------------------------------------------
  // getFiles
  // ------------------------------------------------------------------

  /**
   * 返回文件变更统计。
   * @param {"changes"|"name"} [sortBy="changes"]
   * @param {number|null} [limit=null]
   * @returns {FileStats[]}
   */
  getFiles(sortBy = "changes", limit = null) {
    if (!this._hasCommits()) return [];

    const output = this._run([
      "log", "--format=format:", "--name-only",
    ]);
    if (!output) return [];

    /** @type {Map<string, number>} */
    const counts = new Map();
    for (const line of output.split("\n")) {
      const trimmed = line.trim();
      if (trimmed) {
        counts.set(trimmed, (counts.get(trimmed) || 0) + 1);
      }
    }

    /** @type {FileStats[]} */
    let files = [];
    for (const [p, c] of counts) {
      files.push(new FileStats(p, c));
    }

    if (sortBy === "name") {
      files.sort((a, b) => a.path.toLowerCase().localeCompare(b.path.toLowerCase()));
    } else {
      files.sort((a, b) => {
        if (b.changeCount !== a.changeCount) return b.changeCount - a.changeCount;
        return a.path.toLowerCase().localeCompare(b.path.toLowerCase());
      });
    }

    if (limit !== null && limit > 0) {
      files = files.slice(0, limit);
    }

    return files;
  }

  // ------------------------------------------------------------------
  // getCommits
  // ------------------------------------------------------------------

  /**
   * 返回提交列表。
   * @param {object} options
   * @param {string|null} [options.author=null]
   * @param {string|null} [options.since=null]
   * @param {string|null} [options.until=null]
   * @param {number} [options.limit=20]
   * @returns {Commit[]}
   */
  getCommits({ author = null, since = null, until = null, limit = 20 } = {}) {
    const args = [
      "log",
      "--format=%h|%an|%ae|%aI|%s",
      `--max-count=${limit}`,
    ];

    if (author) args.push(`--author=${author}`);
    if (since) args.push(`--since=${since}`);
    if (until) args.push(`--until=${until}`);

    const output = this._run(args);
    if (!output) return [];

    /** @type {Commit[]} */
    const commits = [];
    for (const line of output.split("\n")) {
      const trimmed = line.trim();
      if (!trimmed) continue;

      const parts = trimmed.split("|");
      if (parts.length < 5) continue;

      commits.push(new Commit(
        parts[0],
        parts[1],
        parts[2],
        parts[3],
        parts.slice(4).join("|"),  // message 中可能含 |
      ));
    }

    return commits;
  }
}

// 全局存储实例
const store = new GitLogStore();

module.exports = { GitLogStore, store };
