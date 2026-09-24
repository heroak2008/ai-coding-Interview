/**
 * 命令处理函数
 */

const { store } = require("../storage/procstore");


// ================================================================
// F1: inspect — 单进程指标详情
// ================================================================
function cmdInspect(args) {
    // TODO: implement
    console.log("TODO: implement inspect command");
}


// ================================================================
// F2: top — 按指标排行
// ================================================================
function cmdTop(args) {
    // TODO: implement
    console.log("TODO: implement top command");
}


// ================================================================
// F3: alerts — 阈值告警
// ================================================================
function cmdAlerts(args) {
    // TODO: implement
    console.log("TODO: implement alerts command");
}


// ================================================================
// F4: summary — 一组进程总览
// ================================================================
function cmdSummary(args) {
    // TODO: implement
    console.log("TODO: implement summary command");
}


// ================================================================
// F5: stats — 指标分布统计
// ================================================================
function cmdStats(args) {
    // TODO: implement
    console.log("TODO: implement stats command");
}


module.exports = { cmdInspect, cmdTop, cmdAlerts, cmdSummary, cmdStats };
