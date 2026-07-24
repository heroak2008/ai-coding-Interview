"""log-parser — 日志解析命令行工具"""

import argparse
import sys

from commands.parse import cmd_errors, cmd_parse, cmd_stats, cmd_timeline


parser = argparse.ArgumentParser(
    prog="log-parser",
    description="Application log parser and analyzer",
)

subparsers = parser.add_subparsers(dest="command")

# parse
p = subparsers.add_parser("parse", help="Parse log file into structured entries")
p.add_argument("file", type=str, help="Path to log file")

# stats
p = subparsers.add_parser("stats", help="Show log level statistics")
p.add_argument("file", type=str, help="Path to log file")
p.add_argument("--level", type=str, default=None, help="Filter by level (DEBUG/INFO/WARN/ERROR)")

# errors
p = subparsers.add_parser("errors", help="Extract error patterns")
p.add_argument("file", type=str, help="Path to log file")
p.add_argument("--pattern", type=str, default=None, help="Regex pattern to match errors")
p.add_argument("--limit", type=int, default=None, help="Max number of patterns to return")

# timeline
p = subparsers.add_parser("timeline", help="Show timeline distribution")
p.add_argument("file", type=str, help="Path to log file")
p.add_argument("--interval", choices=["1m", "1h", "1d"], default="1h", help="Time bucket interval")

args = parser.parse_args()

try:
    if args.command == "parse":
        cmd_parse(args)
    elif args.command == "stats":
        cmd_stats(args)
    elif args.command == "errors":
        cmd_errors(args)
    elif args.command == "timeline":
        cmd_timeline(args)
    else:
        parser.print_help()
except (FileNotFoundError, ValueError) as e:
    print(f"错误: {e}", file=sys.stderr)
    sys.exit(1)