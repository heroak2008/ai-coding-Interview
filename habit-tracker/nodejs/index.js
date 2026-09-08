/**
 * habit-tracker — 习惯打卡命令行工具
 */

const {
  cmdAdd,
  cmdCheckin,
  cmdStreak,
  cmdReport,
} = require("./commands/habit");
const { HabitStore, RuntimeError } = require("./storage/habitstore");

/**
 * 简易参数解析。返回对象 { command, name, target, habit, date, note, period }。
 */
function parseArgs(argv) {
  const args = { command: null };
  const positional = [];

  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === "--name" && i + 1 < argv.length) {
      args.name = argv[++i];
    } else if (a === "--target" && i + 1 < argv.length) {
      args.target = parseInt(argv[++i], 10);
    } else if (a === "--habit" && i + 1 < argv.length) {
      args.habit = argv[++i];
    } else if (a === "--date" && i + 1 < argv.length) {
      args.date = argv[++i];
    } else if (a === "--note" && i + 1 < argv.length) {
      args.note = argv[++i];
    } else if (a === "--db" && i + 1 < argv.length) {
      args.db = argv[++i];
    } else if (a === "--period" && i + 1 < argv.length) {
      args.period = argv[++i];
    } else if (!a.startsWith("--")) {
      positional.push(a);
    }
  }

  args.command = positional[0] || null;
  return args;
}

const args = parseArgs(process.argv.slice(2));

if (args.db) {
  try {
    const persistentStore = new HabitStore(args.db);
    const ch = require("./commands/habit");
    ch.store = persistentStore;
  } catch (e) {
    if (e instanceof RuntimeError) {
      console.error(`错误: ${e.message}`);
      process.exit(1);
    }
    throw e;
  }
}

try {
  switch (args.command) {
    case "add":
      cmdAdd(args);
      break;
    case "checkin":
      cmdCheckin(args);
      break;
    case "streak":
      cmdStreak(args);
      break;
    case "report":
      cmdReport(args);
      break;
    default:
      console.log("Usage: node index.js <add|checkin|streak|report> [options]");
      console.log("");
      console.log("Commands:");
      console.log("  add      --name NAME --target N");
      console.log('  checkin  --habit NAME [--date YYYY-MM-DD] [--note "text"]');
      console.log("  streak   [--habit NAME]");
      console.log("  report   [--period week|month]");
      process.exit(0);
  }
} catch (e) {
  if (e instanceof RuntimeError) {
    console.error(`错误: ${e.message}`);
    process.exit(1);
  }
  if (e.message.includes("already exists") || e.message.includes("not found") || e.message.includes("Already checked in")) {
    console.error(`错误: ${e.message}`);
    process.exit(2);
  }
  throw e;
}