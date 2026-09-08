/**
 * 命令处理函数
 */

const { store } = require("../storage/cronstore");


// ================================================================
// F1: lint — 校验表达式合法性
// ================================================================
function cmdLint(args) {
    // TODO: implement
    console.log("TODO: implement lint command");
}


// ================================================================
// F2: list — 解析展示所有条目
// ================================================================
function cmdList(args) {
    // TODO: implement
    console.log("TODO: implement list command");
}


// ================================================================
// F3: next — 未来 N 次触发时间
// ================================================================
function cmdNext(args) {
    // TODO: implement
    console.log("TODO: implement next command");
}


// ================================================================
// F4: stats — 频率分布
// ================================================================
function cmdStats(args) {
    // TODO: implement
    console.log("TODO: implement stats command");
}


// ================================================================
// F5: overlaps — 重叠检测
// ================================================================
function cmdOverlaps(args) {
    // TODO: implement
    console.log("TODO: implement overlaps command");
}


module.exports = { cmdLint, cmdList, cmdNext, cmdStats, cmdOverlaps };
