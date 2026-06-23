/**
 * 命令处理函数
 *
 * TODO: 请参考 FEATURES.md 中的功能需求和存储层接口，补全以下命令处理函数。
 */

const { loader } = require("../storage/jsonloader");


// ================================================================
// F1: diff — 深度差异对比
// ================================================================
function cmdDiff(args) {
  // TODO: 调用 loader.load(args.file1), loader.load(args.file2)
  // TODO: 调用 loader.deepCompare(obj1, obj2, { strict: false })
  // TODO: 遍历 DiffEntry 列表，输出: "path: type — old_value → new_value"
  // TODO: 如果 entries 为空，输出 "No differences found."
  console.log("TODO: implement diff command");
}


// ================================================================
// F2: keys — 顶层键比较
// ================================================================
function cmdKeys(args) {
  // TODO: 调用 loader.load() 加载两个文件
  // TODO: 找出只在 file1 中的顶层 key，和只在 file2 中的顶层 key
  // TODO: 输出 "Only in file1: [key1, key2]" 和 "Only in file2: [key3]"
  // TODO: 如果两文件顶层 key 完全相同，输出 "Both files have the same keys."
  console.log("TODO: implement keys command");
}


// ================================================================
// F3: summary — 差异统计摘要
// ================================================================
function cmdSummary(args) {
  // TODO: 调用 loader.load() + loader.deepCompare()
  // TODO: 输出: added=X, removed=Y, changed=Z, type_mismatches=M, total=N
  console.log("TODO: implement summary command");
}


// ================================================================
// F4: strict — 类型严格对比
// ================================================================
function cmdStrict(args) {
  // TODO: 调用 loader.load() + loader.deepCompare({ strict: true })
  // TODO: TYPE_MISMATCH 类型的差异也要输出
  // TODO: 格式同 diff 命令
  console.log("TODO: implement strict command");
}


module.exports = { cmdDiff, cmdKeys, cmdSummary, cmdStrict };
