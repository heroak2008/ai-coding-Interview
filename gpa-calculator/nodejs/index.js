const { cmdCalc, cmdDetail, cmdPredict, cmdRank } = require("./commands/gpa");

function parseArgs(argv) {
  const args = { command: null };
  const positional = [];
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === "--semester" && i + 1 < argv.length) { args.semester = argv[++i]; }
    else if (a === "--plan" && i + 1 < argv.length) { args.plan = argv[++i]; }
    else if (!a.startsWith("--")) { positional.push(a); }
  }
  args.command = positional[0] || null;
  return args;
}

const args = parseArgs(process.argv.slice(2));

try {
  switch (args.command) {
    case "calc": cmdCalc(args); break;
    case "detail": cmdDetail(args); break;
    case "predict": cmdPredict(args); break;
    case "rank": cmdRank(args); break;
    default:
      console.log("Usage: node index.js <calc|detail|predict|rank> [options]");
      process.exit(0);
  }
} catch (e) {
  if (e.message.includes("Invalid grade") || e.message.includes("Credits must")) {
    console.error(`错误: ${e.message}`);
    process.exit(2);
  }
  console.error(`错误: ${e.message}`);
  process.exit(1);
}