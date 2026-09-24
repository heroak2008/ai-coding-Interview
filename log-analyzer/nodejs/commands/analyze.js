/**
 * 命令处理函数
 */

const { parser } = require("../storage/logparser");


// ================================================================
// F1: summary — 总体统计摘要
// ================================================================
function cmdSummary(args) {
  // TODO: implement
  console.log("TODO: implement summary command");
}


// ================================================================
// F2: top — Top N 排行（按 IP 或路径）
// ================================================================
function cmdTop(args) {
  // TODO: implement
  console.log("TODO: implement top command");
}


// ================================================================
// F3: errors — 错误请求列表（4xx/5xx）
// ================================================================
function cmdErrors(args) {
  // TODO: implement
  console.log("TODO: implement errors command");
}


// ================================================================
// F4: stats — 状态码分布统计
// ================================================================
function cmdStats(args) {
  // TODO: implement
  console.log("TODO: implement stats command");
}


module.exports = { cmdSummary, cmdTop, cmdErrors, cmdStats };
