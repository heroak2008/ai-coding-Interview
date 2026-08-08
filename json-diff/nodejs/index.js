/**
 * json-diff — JSON 深度对比命令行工具
 */

const { cmdDiff, cmdKeys, cmdSummary, cmdStrict } = require("./commands/diff");

/**
 * 简易参数解析。返回对象 { command, file1, file2 }。
 */
function parseArgs(argv) {
  const args = { command: null, file1: null, file2: null, arrays: false, format: "text" };
  const positional = [];

  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === "--arrays") {
      args.arrays = true; // F5: 数组元素级对比
    } else if (a === "--deep") {
      args.deep = true; // F7: 嵌套键路径比较
    } else if (a === "--ignore-keys") {
      args.ignoreKeys = argv[i + 1] || ""; // F8: 忽略指定键
      i++;
    } else if (a === "--format") {
      args.format = argv[i + 1] || "text"; // F6: summary 结构化输出
      i++;
    } else if (!a.startsWith("--")) {
      positional.push(a);
    }
  }

  args.command = positional[0] || null;
  args.file1 = positional[1] || null;
  args.file2 = positional[2] || null;
  return args;
}

const args = parseArgs(process.argv.slice(2));

// 参数数量校验
if (!args.command || !args.file1 || !args.file2) {
  console.log("Usage: node index.js <diff|keys|summary|strict> <file1> <file2>");
  console.log("");
  console.log("Commands:");
  console.log("  diff     Deep comparison of two JSON files");
  console.log("  keys     Compare top-level keys of two JSON files");
  console.log("  summary  Summary of differences between two JSON files");
  console.log("  strict   Type-strict comparison of two JSON files");
  process.exit(args.command ? 2 : 0);
}

try {
  switch (args.command) {
    case "diff":
      cmdDiff(args);
      break;
    case "keys":
      cmdKeys(args);
      break;
    case "summary":
      cmdSummary(args);
      break;
    case "strict":
      cmdStrict(args);
      break;
    default:
      console.error(`错误: unknown command '${args.command}'`);
      process.exit(2);
  }
} catch (e) {
  console.error(`错误: ${e.message}`);
  process.exit(1);
}
