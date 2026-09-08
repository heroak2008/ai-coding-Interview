/**
 * cron-doctor — crontab 校验与预测 CLI
 */

const {
    cmdLint,
    cmdList,
    cmdNext,
    cmdStats,
    cmdOverlaps,
} = require("./commands/doctor");

/**
 * 简易参数解析。返回对象 { command, file, entry, fromTime, count, window, duration, format }。
 */
function parseArgs(argv) {
    const args = { command: null };
    const positional = [];

    for (let i = 0; i < argv.length; i++) {
        const a = argv[i];
        if (a === "--from" && i + 1 < argv.length) {
            args.fromTime = argv[++i];
        } else if (a === "--count" && i + 1 < argv.length) {
            args.count = parseInt(argv[++i], 10);
        } else if (a === "--window" && i + 1 < argv.length) {
            args.window = parseInt(argv[++i], 10);
        } else if (a === "--duration" && i + 1 < argv.length) {
            args.duration = parseInt(argv[++i], 10);
        } else if (a === "--format" && i + 1 < argv.length) {
            args.format = argv[++i];
        } else if (!a.startsWith("--")) {
            positional.push(a);
        }
    }

    args.command = positional[0] || null;
    if (positional.length > 1) args.file = positional[1];
    if (positional.length > 2 && args.command === "next") {
        args.entry = parseInt(positional[2], 10);
    }
    return args;
}

function parseFrom(raw) {
    const cleaned = raw.replace(" ", "T");
    try {
        let iso = cleaned;
        if (iso.endsWith("Z")) iso = iso.slice(0, -1) + "+00:00";
        const dt = new Date(iso);
        if (isNaN(dt.getTime())) throw new Error("invalid date");
        return dt;
    } catch (e) {
        throw new Error(`非法 --from 时间格式: ${raw}`);
    }
}

const args = parseArgs(process.argv.slice(2));

// 解析 --from
if (["next", "stats", "overlaps"].includes(args.command)) {
    try {
        args.fromDt = parseFrom(args.fromTime);
    } catch (e) {
        console.error(`错误: ${e.message}`);
        process.exit(2);
    }
}

try {
    switch (args.command) {
        case "lint":
            cmdLint(args);
            break;
        case "list":
            cmdList(args);
            break;
        case "next":
            cmdNext(args);
            break;
        case "stats":
            cmdStats(args);
            break;
        case "overlaps":
            cmdOverlaps(args);
            break;
        default:
            console.log("Usage: node index.js <lint|list|next|stats|overlaps> [options]");
            console.log("");
            console.log("Commands:");
            console.log("  lint <file>                          Validate cron expressions");
            console.log("  list <file>                           List all entries");
            console.log("  next <file> <entry> --from T --count N  Predict next N triggers");
            console.log("  stats <file> --from T --window H       Frequency distribution");
            console.log("  overlaps <file> --from T --duration M --window H  Detect overlaps");
            process.exit(0);
    }
} catch (e) {
    if (/entry|from|format|invalid|非法/.test(e.message)) {
        console.error(`错误: ${e.message}`);
        process.exit(2);
    }
    console.error(`错误: ${e.message}`);
    process.exit(1);
}
