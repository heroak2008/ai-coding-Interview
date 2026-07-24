const { cmdCheck, cmdAdd, cmdFree, cmdWeek } = require("./commands/schedule");

function parseArgs(argv) {
  const args = { command: null };
  const positional = [];
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === "--date" && i + 1 < argv.length) args.date = argv[++i];
    else if (a === "--start" && i + 1 < argv.length) args.start = argv[++i];
    else if (a === "--end" && i + 1 < argv.length) args.end = argv[++i];
    else if (a === "--title" && i + 1 < argv.length) args.title = argv[++i];
    else if (a === "--location" && i + 1 < argv.length) args.location = argv[++i];
    else if (!a.startsWith("--")) positional.push(a);
  }
  args.command = positional[0] || null;
  return args;
}

const args = parseArgs(process.argv.slice(2));

try {
  switch (args.command) {
    case "check": cmdCheck(args); break;
    case "add": cmdAdd(args); break;
    case "free": cmdFree(args); break;
    case "week": cmdWeek(args); break;
    default:
      console.log("Usage: node index.js <check|add|free|week> [options]");
      process.exit(0);
  }
} catch (e) {
  if (e.message.includes("Invalid date") || e.message.includes("Invalid time") || e.message.includes("must be before")) {
    console.error(`错误: ${e.message}`);
    process.exit(2);
  }
  console.error(`错误: ${e.message}`);
  process.exit(1);
}