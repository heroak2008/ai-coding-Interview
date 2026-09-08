"""proc-monitor — 进程资源监控 CLI"""

import argparse
import sys

from commands.monitor import (
    cmd_alerts,
    cmd_inspect,
    cmd_stats,
    cmd_summary,
    cmd_top,
)


def parse_pids(raw: str) -> list[int]:
    """把逗号分隔的 pid 串解析为 int 列表。非法格式直接 raise ValueError。"""
    pids = []
    for part in raw.split(","):
        part = part.strip()
        if not part:
            continue
        if not part.lstrip("-").isdigit():
            raise ValueError(f"非法 pid: {part}")
        pids.append(int(part))
    if not pids:
        raise ValueError("至少需要一个 pid")
    return pids


parser = argparse.ArgumentParser(
    prog="proc-monitor",
    description="Process resource monitor (cpu/mem/fd/thread)",
)

subparsers = parser.add_subparsers(dest="command")

# inspect <pid>
p = subparsers.add_parser("inspect", help="Show metrics of a single process")
p.add_argument("pid", type=int, help="Process ID")

# top <pids> --by --limit
p = subparsers.add_parser("top", help="Rank processes by a metric")
p.add_argument("pids", type=str, help="Comma-separated process IDs")
p.add_argument("--by", type=str, required=True,
               choices=["memory", "fd", "thread"],
               help="Metric to rank by")
p.add_argument("--limit", type=int, default=None,
               help="Max number of entries to show")

# alerts <pids> --mem --fd --thread
p = subparsers.add_parser("alerts", help="Threshold-based alerts")
p.add_argument("pids", type=str, help="Comma-separated process IDs")
p.add_argument("--mem", type=int, default=None, help="Memory threshold (MB)")
p.add_argument("--fd", type=int, default=None, help="File descriptor threshold")
p.add_argument("--thread", type=int, default=None, help="Thread count threshold")

# summary <pids>
p = subparsers.add_parser("summary", help="Aggregate overview of processes")
p.add_argument("pids", type=str, help="Comma-separated process IDs")

# stats <pids> --by
p = subparsers.add_parser("stats", help="Metric distribution statistics")
p.add_argument("pids", type=str, help="Comma-separated process IDs")
p.add_argument("--by", type=str, required=True,
               choices=["memory", "fd", "thread"],
               help="Metric to compute distribution for")

args = parser.parse_args()

# 解析 pids 字段（top/alerts/summary/stats 都有 pids）
if args.command in ("top", "alerts", "summary", "stats"):
    args.pids = parse_pids(args.pids)

try:
    if args.command == "inspect":
        cmd_inspect(args)
    elif args.command == "top":
        cmd_top(args)
    elif args.command == "alerts":
        cmd_alerts(args)
    elif args.command == "summary":
        cmd_summary(args)
    elif args.command == "stats":
        cmd_stats(args)
    else:
        parser.print_help()
except ValueError as e:
    # pid 解析错误等用户输入问题
    print(f"错误: {e}", file=sys.stderr)
    sys.exit(2)
except RuntimeError as e:
    print(f"错误: {e}", file=sys.stderr)
    sys.exit(1)
