/**
 * log-analyzer — Web 访问日志分析命令行工具
 */

const { cmdSummary, cmdTop, cmdErrors, cmdStats } = require("./commands/analyze");

/**
 * 简易参数解析。返回对象 { command, logfile, by, limit, ... }。
 */
function parseArgs(argv) {
  const args = { command: null, logfile: null, by: "ip", limit: 10, byHour: false, format: "text" };
  const positional = [];

  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === "--by") {
      args.by = argv[i + 1] || "ip"; // F2: 按 ip 或 path 排行
      i++;
    } else if (a === "--limit") {
      args.limit = parseInt(argv[i + 1] || "10", 10); // F2: Top N
      i++;
    } else if (a === "--by-hour") {
      args.byHour = true; // F5: 按小时分布统计
    } else if (a === "--format") {
      args.format = argv[i + 1] || "text"; // F6: stats 结构化输出
      i++;
    } else if (a === "--status") {
      args.status = argv[i + 1] || ""; // F7: 指定状态码过滤
      i++;
    } else if (a === "--exclude-status") {
      args.excludeStatus = argv[i + 1] || ""; // F8: 排行时排除指定状态码
      i++;
    } else if (!a.startsWith("--")) {
      positional.push(a);
    }
  }

  args.command = positional[0] || null;
  args.logfile = positional[1] || null;
  return args;
}

const args = parseArgs(process.argv.slice(2));

// 参数数量校验
if (!args.command || !args.logfile) {
  console.log("Usage: node index.js <summary|top|errors|stats> <logfile>");
  console.log("");
  console.log("Commands:");
  console.log("  summary  Overall statistics of an access log");
  console.log("  top      Top N ranking by IP or path");
  console.log("  errors   List error requests (4xx/5xx)");
  console.log("  stats    Status code distribution");
  process.exit(args.command ? 2 : 0);
}

try {
  switch (args.command) {
    case "summary":
      cmdSummary(args);
      break;
    case "top":
      cmdTop(args);
      break;
    case "errors":
      cmdErrors(args);
      break;
    case "stats":
      cmdStats(args);
      break;
    default:
      console.error(`错误: unknown command '${args.command}'`);
      process.exit(2);
  }
} catch (e) {
  console.error(`错误: ${e.message}`);
  process.exit(1);
}
