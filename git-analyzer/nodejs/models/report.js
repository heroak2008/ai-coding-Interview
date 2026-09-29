/**
 * Git 分析数据模型
 */

class Commit {
  /**
   * @param {string} hash - short hash
   * @param {string} author
   * @param {string} email
   * @param {string} date - ISO format string
   * @param {string} message - first line only
   */
  constructor(hash, author, email, date, message) {
    this.hash = hash;
    this.author = author;
    this.email = email;
    this.date = date;
    this.message = message;
  }
}

class AuthorStats {
  /**
   * @param {string} name
   * @param {string} email
   * @param {number} commitCount
   */
  constructor(name, email, commitCount) {
    this.name = name;
    this.email = email;
    this.commitCount = commitCount;
  }
}

class FileStats {
  /**
   * @param {string} path
   * @param {number} changeCount
   */
  constructor(path, changeCount) {
    this.path = path;
    this.changeCount = changeCount;
  }
}

class Summary {
  constructor() {
    /** @type {number} */
    this.totalCommits = 0;
    /** @type {number} */
    this.totalAuthors = 0;
    /** @type {number} */
    this.totalFiles = 0;
    /** @type {string} */
    this.firstCommit = "";
    /** @type {string} */
    this.lastCommit = "";
    /** @type {string} */
    this.repoPath = "";
  }
}

module.exports = { Commit, AuthorStats, FileStats, Summary };
