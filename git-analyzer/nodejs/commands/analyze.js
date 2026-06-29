/**
 * 命令处理函数
 */

const { store } = require("../storage/gitlog");


// ================================================================
// F1: summary — 仓库概览
// ================================================================
function cmdSummary(args) {
  // TODO: implement
  console.log("TODO: implement summary command");
}


// ================================================================
// F2: authors — 作者排行
// F3: authors --sort name — 按名称排序
// ================================================================
function cmdAuthors(args) {
  // TODO: implement
  console.log("TODO: implement authors command");
}


// ================================================================
// F4: files — 文件变更排行
// ================================================================
function cmdFiles(args) {
  // TODO: implement
  console.log("TODO: implement files command");
}


// ================================================================
// F5: commits — 最近提交
// F6: commits --author --since --until --limit — 组合过滤
// ================================================================
function cmdCommits(args) {
  // TODO: implement
  console.log("TODO: implement commits command");
}


module.exports = { cmdSummary, cmdAuthors, cmdFiles, cmdCommits };
