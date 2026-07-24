const { cmdParse, cmdCalendar, cmdConflict, cmdExport } = require("./commands/syllabus");

function parseArgs(argv) {
  const args = { command: null };
  const positional = [];
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === "--file" && i + 1 < argv.length) args.file = argv[++i];
    else if (a === "--course" && i + 1 < argv.length) args.course = argv[++i];
    else if (a === "--format" && i + 1 < argv.length) args.format = argv[++i];
    else if (!a.startsWith("--")) positional.push(a);
  }
  args.command = positional[0] || null;
  return args;
}

const args = parseArgs(process.argv.slice(2));

try {
  switch (args.command) {
    case "parse": cmdParse(args); break;
    case "calendar": cmdCalendar(args); break;
    case "conflict": cmdConflict(args); break;
    case "export": cmdExport(args); break;
    default:
      console.log("Usage: node index.js <parse|calendar|conflict|export> [options]");
      process.exit(0);
  }
} catch (e) {
  if (e.message.includes("not found") || e.message.includes("ENOENT")) {
    console.error(`错误: ${e.message}`);
    process.exit(2);
  }
  console.error(`错误: ${e.message}`);
  process.exit(1);
}