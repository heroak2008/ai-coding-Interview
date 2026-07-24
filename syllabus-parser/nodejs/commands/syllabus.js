/**
 * 大纲命令处理函数
 */

const { store } = require("../storage/syllabusstore");
const fs = require("fs");


// ================================================================
// F1/F2: parse — 解析大纲
// ================================================================
function cmdParse(args) {
  // TODO: implement

}


// ================================================================
// F3: calendar — 生成日历视图
// ================================================================
function cmdCalendar(args) {
  // TODO: implement

}


// ================================================================
// F4: conflict — 检测截止日期冲突
// ================================================================
function cmdConflict(args) {
  // TODO: implement

}


// ================================================================
// F5/F6: export — 导出结构化数据
// ================================================================
function cmdExport(args) {
  // TODO: implement

}


module.exports = { cmdParse, cmdCalendar, cmdConflict, cmdExport };
