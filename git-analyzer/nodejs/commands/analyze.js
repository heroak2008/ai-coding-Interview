/**
 * 命令处理函数
 *
 * TODO: 请参考 FEATURES.md 中的功能需求和存储层接口，补全以下命令处理函数。
 */

const { store } = require("../storage/gitlog");


// ================================================================
// F1: summary — 仓库概览
// ================================================================
function cmdSummary(args) {
  // TODO: 调用 store.getSummary()
  // TODO: 格式化输出：总提交数、作者数、文件数、首次/最后提交日期
  // TODO: 如果 Summary 中 totalCommits 为 0，输出 "No commits found in repository."
  console.log("TODO: implement summary command");
}


// ================================================================
// F2: authors — 作者排行
// F3: authors --sort name — 按名称排序
// ================================================================
function cmdAuthors(args) {
  // TODO: 从 args.sort 读取排序方式（默认 "commits"）
  // TODO: 校验 sort 参数值，非法则输出错误并 process.exit(2)
  // TODO: 调用 store.getAuthors(sortBy=sort)
  // TODO: 格式化输出每行: "{rank}. {name} <{email}> — {commitCount} commits"
  // TODO: 无作者时输出 "No authors found."
  console.log("TODO: implement authors command");
}


// ================================================================
// F4: files — 文件变更排行
// ================================================================
function cmdFiles(args) {
  // TODO: 从 args.sort 和 args.limit 读取参数（sort 默认 "changes"）
  // TODO: 校验 sort 参数值，非法则 process.exit(2)
  // TODO: 调用 store.getFiles(sortBy, limit)
  // TODO: 格式化输出每行: "{rank}. {path} — {changeCount} changes"
  // TODO: 无结果时输出 "No files found."
  console.log("TODO: implement files command");
}


// ================================================================
// F5: commits — 最近提交
// F6: commits --author --since --until --limit — 组合过滤
// ================================================================
function cmdCommits(args) {
  // TODO: 从 args 读取 author, since, until, limit（limit 默认 20）
  // TODO: 校验 since/until 日期格式（YYYY-MM-DD），非法则输出错误并 process.exit(2)
  // TODO: 调用 store.getCommits({ author, since, until, limit })
  // TODO: 格式化输出每行: "{hash}  {date}  {author}  {message}"
  // TODO: 无结果时输出 "No commits match the given filters."
  console.log("TODO: implement commits command");
}


module.exports = { cmdSummary, cmdAuthors, cmdFiles, cmdCommits };
