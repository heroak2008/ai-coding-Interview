/**
 * proc-monitor — 进程资源监控 CLI
 */

const {
    cmdInspect,
    cmdTop,
    cmdAlerts,
    cmdSummary,
    cmdStats,
} = require("./commands/monitor");

/**
 * 简易参数解析。返回对象 { command, pid, pids, by, limit, mem, fd, thread, format, watch }。
 */
function parseArgs(argv) {
    const args = { command: null };
    const positional = [];

    for (let i = 0; i < argv.length; i++) {
        const a = argv[i];
        if (a === "--by" && i + 1 < argv.length) {
            args.by = argv[++i];
        } else if (a === "--limit" && i + 1 < argv.length) {
            args.limit = parseInt(argv[++i], 10);
        } else if (a === "--mem" && i + 1 < argv.length) {
            args.mem = parseInt(argv[++i], 10);
        } else if (a === "--fd" && i + 1 < argv.length) {
            args.fd = parseInt(argv[++i], 10);
        } else if (a === "--thread" && i + 1 < argv.length) {
            args.thread = parseInt(argv[++i], 10);
        } else if (a === "--format" && i + 1 < argv.length) {
            args.format = argv[++i];
        } else if (a === "--watch" && i + 1 < argv.length) {
            args.watch = parseInt(argv[++i], 10);
        } else if (!a.startsWith("--")) {
            positional.push(a);
        }
    }

    args.command = positional[0] || null;
    if (positional.length > 1) {
        // inspect 用 pid（单个）；其余用 pids（逗号分隔）
        if (args.command === "inspect") {
            args.pid = parseInt(positional[1], 10);
        } else {
            args.pids = positional[1];
        }
    }
    return args;
}

function parsePids(raw) {
    const pids = [];
    for (const part of String(raw).split(",")) {
        const trimmed = part.trim();
        if (!trimmed) continue;
        if (!/^-?\d+$/.test(trimmed)) {
            throw new Error(`非法 pid: ${trimmed}`);
        }
        pids.push(parseInt(trimmed, 10));
    }
    if (pids.length === 0) throw new Error("至少需要一个 pid");
    return pids;
}

const args = parseArgs(process.argv.slice(2));

try {
    switch (args.command) {
        case "inspect":
            cmdInspect(args);
            break;
        case "top":
            args.pids = parsePids(args.pids);
            cmdTop(args);
            break;
        case "alerts":
            args.pids = parsePids(args.pids);
            cmdAlerts(args);
            break;
        case "summary":
            args.pids = parsePids(args.pids);
            cmdSummary(args);
            break;
        case "stats":
            args.pids = parsePids(args.pids);
            cmdStats(args);
            break;
        default:
            console.log("Usage: node index.js <inspect|top|alerts|summary|stats> [options]");
            console.log("");
            console.log("Commands:");
            console.log("  inspect <pid>                          Show metrics of a process");
            console.log("  top <pids> --by memory|fd|thread        Rank processes by metric");
            console.log("  alerts <pids> [--mem M] [--fd F]        Threshold alerts");
            console.log("  summary <pids>                          Aggregate overview");
            console.log("  stats <pids> --by memory|fd|thread      Metric distribution");
            process.exit(0);
    }
} catch (e) {
    if (e instanceof Error && /pid/.test(e.message)) {
        console.error(`错误: ${e.message}`);
        process.exit(2);
    }
    console.error(`错误: ${e.message}`);
    process.exit(1);
}
