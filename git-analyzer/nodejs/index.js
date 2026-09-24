/**
 * git-analyzer — Git 仓库分析命令行工具
 */

const {
  cmdSummary,
  cmdAuthors,
  cmdFiles,
  cmdCommits,
} = require("./commands/analyze");

/**
 * 简易参数解析。返回对象 { command, sort, limit, author, since, until, grep, format }。
 */
function parseArgs(argv) {
  const args = { command: null };
  const positional = [];

  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === "--sort" && i + 1 < argv.length) {
      args.sort = argv[++i];
    } else if (a === "--limit" && i + 1 < argv.length) {
      args.limit = parseInt(argv[++i], 10);
    } else if (a === "--author" && i + 1 < argv.length) {
      args.author = argv[++i];
    } else if (a === "--grep" && i + 1 < argv.length) {
      args.grep = argv[++i];
    } else if (a === "--since" && i + 1 < argv.length) {
      args.since = argv[++i];
    } else if (a === "--until" && i + 1 < argv.length) {
      args.until = argv[++i];
    } else if (a === "--format" && i + 1 < argv.length) {
      args.format = argv[++i];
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
    case "summary":
      cmdSummary(args);
      break;
    case "authors":
      cmdAuthors(args);
      break;
    case "files":
      cmdFiles(args);
      break;
    case "commits":
      cmdCommits(args);
      break;
    default:
      console.log("Usage: node index.js <summary|authors|files|commits> [options]");
      console.log("");
      console.log("Commands:");
      console.log("  summary                Show repository overview");
      console.log("  authors  [--sort name] List authors by commit count");
      console.log("  files    [--sort name] [--limit N] List most-changed files");
      console.log("  commits  [--author X] [--since Y] [--until Z] [--limit N]");
      console.log("  所有命令支持 [--format text|json]");
      process.exit(0);
  }
} catch (e) {
  console.error(`错误: ${e.message}`);
  process.exit(1);
}

