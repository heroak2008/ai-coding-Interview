"""cron-doctor — crontab 校验与预测 CLI"""

import argparse
import sys
from datetime import datetime, timezone

from commands.doctor import (
    cmd_lint,
    cmd_list,
    cmd_next,
    cmd_overlaps,
    cmd_stats,
)


def parse_from(raw: str) -> datetime:
    """解析 --from 为 UTC datetime。非法格式 raise ValueError。"""
    # 接受 2026-01-01T00:00:00Z 或 2026-01-01 00:00:00
    cleaned = raw.replace(" ", "T")
    if cleaned.endswith("Z"):
        cleaned = cleaned[:-1]
        dt = datetime.fromisoformat(cleaned)
        return dt.replace(tzinfo=timezone.utc)
    dt = datetime.fromisoformat(cleaned)
    # 无时区标记视为 UTC
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


parser = argparse.ArgumentParser(
    prog="cron-doctor",
    description="crontab validator and trigger predictor",
)

subparsers = parser.add_subparsers(dest="command")

# lint <file>
p = subparsers.add_parser("lint", help="Validate cron expressions")
p.add_argument("file", type=str, help="Path to crontab file")

# list <file>
p = subparsers.add_parser("list", help="List all entries")
p.add_argument("file", type=str, help="Path to crontab file")

# next <file> <entry> --from --count
p = subparsers.add_parser("next", help="Predict next N trigger times")
p.add_argument("file", type=str, help="Path to crontab file")
p.add_argument("entry", type=int, help="1-based entry index")
p.add_argument("--from", dest="from_time", type=str, required=True,
               help="Start time (UTC ISO8601, e.g. 2026-01-01T00:00:00Z)")
p.add_argument("--count", type=int, default=5, help="Number of triggers")

# stats <file> --from --window
p = subparsers.add_parser("stats", help="Trigger frequency distribution")
p.add_argument("file", type=str, help="Path to crontab file")
p.add_argument("--from", dest="from_time", type=str, required=True,
               help="Start time (UTC ISO8601)")
p.add_argument("--window", type=int, required=True,
               help="Window length in hours")

# overlaps <file> --from --duration --window
p = subparsers.add_parser("overlaps", help="Detect task overlaps")
p.add_argument("file", type=str, help="Path to crontab file")
p.add_argument("--from", dest="from_time", type=str, required=True,
               help="Start time (UTC ISO8601)")
p.add_argument("--duration", type=int, required=True,
               help="Task execution duration in minutes")
p.add_argument("--window", type=int, required=True,
               help="Window length in hours")

args = parser.parse_args()

# 解析 --from（next/stats/overlaps 都有 from_time）
if args.command in ("next", "stats", "overlaps"):
    try:
        args.from_dt = parse_from(args.from_time)
    except ValueError as e:
        print(f"错误: 非法 --from 时间格式: {e}", file=sys.stderr)
        sys.exit(2)

try:
    if args.command == "lint":
        cmd_lint(args)
    elif args.command == "list":
        cmd_list(args)
    elif args.command == "next":
        cmd_next(args)
    elif args.command == "stats":
        cmd_stats(args)
    elif args.command == "overlaps":
        cmd_overlaps(args)
    else:
        parser.print_help()
except ValueError as e:
    # 参数取值错误（非法 entry 索引、非法 cron 表达式等）
    print(f"错误: {e}", file=sys.stderr)
    sys.exit(2)
except RuntimeError as e:
    print(f"错误: {e}", file=sys.stderr)
    sys.exit(1)
