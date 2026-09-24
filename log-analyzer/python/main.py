"""log-analyzer — Web 访问日志分析命令行工具"""

import argparse
import sys

from commands.analyze import cmd_summary, cmd_top, cmd_errors, cmd_stats


parser = argparse.ArgumentParser(
    prog="log-analyzer",
    description="Web access log analysis tool",
)

subparsers = parser.add_subparsers(dest="command")

# summary
p = subparsers.add_parser("summary", help="Overall statistics of an access log")
p.add_argument("logfile", type=str, help="Path to access log file")
p.add_argument("--by-hour", action="store_true", help="Group request counts by hour (F5)")

# top
p = subparsers.add_parser("top", help="Top N ranking by IP or path")
p.add_argument("logfile", type=str, help="Path to access log file")
p.add_argument("--by", type=str, default="ip", choices=["ip", "path"], help="Rank by ip or path")
p.add_argument("--limit", type=int, default=10, help="Max entries to show")
p.add_argument("--exclude-status", type=str, default=None, help="Comma-separated status codes to exclude (F8)")

# errors
p = subparsers.add_parser("errors", help="List error requests (4xx/5xx)")
p.add_argument("logfile", type=str, help="Path to access log file")
p.add_argument("--status", type=str, default=None, help="Comma-separated status codes to filter (F7)")

# stats
p = subparsers.add_parser("stats", help="Status code distribution")
p.add_argument("logfile", type=str, help="Path to access log file")
p.add_argument("--format", type=str, default="text", choices=["text", "json"], help="Output format (F6)")

args = parser.parse_args()

try:
    if args.command == "summary":
        cmd_summary(args)
    elif args.command == "top":
        cmd_top(args)
    elif args.command == "errors":
        cmd_errors(args)
    elif args.command == "stats":
        cmd_stats(args)
    else:
        parser.print_help()
except (FileNotFoundError, ValueError) as e:
    print(f"错误: {e}", file=sys.stderr)
    sys.exit(1)
