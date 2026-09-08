/**
 * csv-query — CSV 查询命令行工具
 */

const {
  cmdSelect,
  cmdFilter,
  cmdSort,
  cmdStats,
  cmdGroup,
  cmdAggregate,
} = require("./commands/query");

/**
 * 简易参数解析。返回对象 { command, csv, columns, where, by, order, column, op, groupBy }。
 */
function parseArgs(argv) {
  const args = { command: null };
  const positional = [];

  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === "--csv" && i + 1 < argv.length) {
      args.csv = argv[++i];
    } else if (a === "--columns" && i + 1 < argv.length) {
      args.columns = argv[++i];
    } else if (a === "--where" && i + 1 < argv.length) {
      args.where = argv[++i];
    } else if (a === "--by" && i + 1 < argv.length) {
      args.by = argv[++i];
    } else if (a === "--agg" && i + 1 < argv.length) {
      args.agg = argv[++i];
    } else if (a === "--order" && i + 1 < argv.length) {
      args.order = argv[++i];
    } else if (a === "--column" && i + 1 < argv.length) {
      args.column = argv[++i];
    } else if (a === "--op" && i + 1 < argv.length) {
      args.op = argv[++i];
    } else if (a === "--group-by" && i + 1 < argv.length) {
      args.groupBy = argv[++i];
    } else if (!a.startsWith("--")) {
      positional.push(a);
    }
  }

  args.command = positional[0] || null;
  return args;
}

const args = parseArgs(process.argv.slice(2));

try {
  switch (args.command) {
    case "select":
      cmdSelect(args);
      break;
    case "filter":
      cmdFilter(args);
      break;
    case "sort":
      cmdSort(args);
      break;
    case "stats":
      cmdStats(args);
      break;
    case "group":
      cmdGroup(args);
      break;
    case "aggregate":
      cmdAggregate(args);
      break;
    default:
      console.log("Usage: node index.js <select|filter|sort|stats|group|aggregate> [options]");
      console.log("");
      console.log("Commands:");
      console.log("  select    --csv file --columns col1,col2");
      console.log("  filter    --csv file --where \"col=val,...\"");
      console.log("  sort      --csv file --by col [--order asc|desc]");
      console.log("  stats     --csv file [--column col]");
      console.log("  group     --csv file --by col [--agg col2]");
      console.log("  aggregate --csv file --column col --op avg|sum|count [--group-by col]");
      process.exit(0);
  }
} catch (e) {
  console.error(`错误: ${e.message}`);
  process.exit(1);
}
