/**
 * todo-cli — 待办事项命令行工具（JSON 文件持久化）
 */

const { cmdAdd, cmdList, cmdDone, cmdRemove, cmdSearch } = require("./commands/todo");

/**
 * 简易参数解析。返回对象 { command, arg, file, done, pending, format, sort, priority }。
 */
function parseArgs(argv) {
  const args = {
    command: null,
    arg: null,
    file: "todos.json",
    done: false,
    pending: false,
    format: "text",
    sort: null,
    priority: "medium",
  };
  const positional = [];

  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === "--file") {
      args.file = argv[i + 1] || "todos.json";
      i++;
    } else if (a === "--done") {
      args.done = true; // F5: 只显示已完成
    } else if (a === "--pending") {
      args.pending = true; // F5: 只显示未完成
    } else if (a === "--format") {
      args.format = argv[i + 1] || "text"; // F6: list 结构化输出
      i++;
    } else if (a === "--sort") {
      args.sort = argv[i + 1] || null; // F8: 按优先级排序
      i++;
    } else if (a === "--priority") {
      args.priority = argv[i + 1] || "medium"; // F8: 设置优先级
      i++;
    } else if (!a.startsWith("--")) {
      positional.push(a);
    }
  }

  args.command = positional[0] || null;
  args.arg = positional[1] || null;
  return args;
}

function printUsage() {
  console.log("Usage: node index.js <add|list|done|remove|search> [arg] [--file todos.json]");
  console.log("");
  console.log("Commands:");
  console.log("  add <title>    Add a new todo item");
  console.log("  list           List todo items");
  console.log("  done <id>      Mark a todo item as completed");
  console.log("  remove <id>    Remove a todo item");
  console.log("  search <kw>    Search todos by title keyword");
}

const args = parseArgs(process.argv.slice(2));

if (!args.command) {
  printUsage();
  process.exit(0);
}

// 参数数量校验
const NEEDS_ARG = ["add", "done", "remove", "search"];
if (NEEDS_ARG.includes(args.command) && args.arg === null) {
  console.error(`错误: command '${args.command}' requires an argument`);
  printUsage();
  process.exit(2);
}

// id 参数必须是整数
if (args.command === "done" || args.command === "remove") {
  const id = Number(args.arg);
  if (!Number.isInteger(id)) {
    console.error(`错误: invalid id '${args.arg}' (expected integer)`);
    process.exit(2);
  }
  args.arg = id;
}

try {
  switch (args.command) {
    case "add":
      cmdAdd(args);
      break;
    case "list":
      cmdList(args);
      break;
    case "done":
      cmdDone(args);
      break;
    case "remove":
      cmdRemove(args);
      break;
    case "search":
      cmdSearch(args);
      break;
    default:
      console.error(`错误: unknown command '${args.command}'`);
      process.exit(2);
  }
} catch (e) {
  console.error(`错误: ${e.message}`);
  process.exit(1);
}
