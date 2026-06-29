/**
 * 命令处理函数
 */

const { store } = require("../storage/csvstore");


// ================================================================
// F1: select — 选择列
// ================================================================
function cmdSelect(args) {
  // TODO: implement
  console.log("TODO: implement select command");
}


// ================================================================
// F2: filter — 条件过滤
// ================================================================
function cmdFilter(args) {
  // TODO: implement
  console.log("TODO: implement filter command");
}


// ================================================================
// F3: sort — 按列排序
// ================================================================
function cmdSort(args) {
  // TODO: implement
  console.log("TODO: implement sort command");
}


// ================================================================
// F4: stats — 列统计
// ================================================================
function cmdStats(args) {
  // TODO: implement
  console.log("TODO: implement stats command");
}


module.exports = { cmdSelect, cmdFilter, cmdSort, cmdStats };
