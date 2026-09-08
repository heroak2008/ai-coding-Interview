/**
 * 命令处理函数
 */

const { TodoStore } = require("../storage/todostore");


// ================================================================
// F1: add — 添加待办事项
// ================================================================
function cmdAdd(args) {
  // TODO: implement
  console.log("TODO: implement add command");
}


// ================================================================
// F2: list — 列出待办事项
// ================================================================
function cmdList(args) {
  // TODO: implement
  console.log("TODO: implement list command");
}


// ================================================================
// F3: done — 标记完成
// ================================================================
function cmdDone(args) {
  // TODO: implement
  console.log("TODO: implement done command");
}


// ================================================================
// F4: remove — 删除待办事项
// ================================================================
function cmdRemove(args) {
  // TODO: implement
  console.log("TODO: implement remove command");
}


// ================================================================
// F7: search — 标题关键词搜索
// ================================================================
function cmdSearch(args) {
  // TODO: implement
  console.log("TODO: implement search command");
}


// ================================================================
// F9: edit — 编辑待办标题
// ================================================================
function cmdEdit(args) {
  // TODO: implement
  console.log("TODO: implement edit command");
}


// ================================================================
// F10: clear — 清空已完成待办
// ================================================================
function cmdClear(args) {
  // TODO: implement
  console.log("TODO: implement clear command");
}


module.exports = { cmdAdd, cmdList, cmdDone, cmdRemove, cmdSearch, cmdEdit, cmdClear };
