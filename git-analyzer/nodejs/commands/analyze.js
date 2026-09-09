/**
 * 命令处理函数
 */

const { store } = require("../storage/gitlog");


// ================================================================
// F1: summary — 仓库概览（F9: --format json）
// ================================================================
function cmdSummary(args) {
  // TODO: implement
  console.log("TODO: implement summary command");
}


// ================================================================
// F2: authors — 作者排行
// F3: authors --sort name — 按名称排序
// F8: authors --since/--until — 时间窗作者统计
// F9: 所有命令 --format json — JSON 输出
// ================================================================
function cmdAuthors(args) {
  // TODO: implement
  console.log("TODO: implement authors command");
}


// ================================================================
// F4: files — 文件变更排行（F9: --format json）
// ================================================================
function cmdFiles(args) {
  // TODO: implement
  console.log("TODO: implement files command");
}


// ================================================================
// F5: commits — 最近提交
// F6: commits --author --since --until --limit — 组合过滤
// F7: commits --grep — 消息过滤
// F9: 所有命令 --format json — JSON 输出
// ================================================================
function cmdCommits(args) {
  // TODO: implement
  console.log("TODO: implement commits command");
}


module.exports = { cmdSummary, cmdAuthors, cmdFiles, cmdCommits };
