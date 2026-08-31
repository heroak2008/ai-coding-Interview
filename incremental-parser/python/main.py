"""incremental-parser — 增量协议解析命令行工具"""

import argparse
import sys

from commands.parse_cmd import cmd_parse, cmd_stats


parser = argparse.ArgumentParser(
    prog="incremental-parser",
    description="Incremental protocol log parser",
)

subparsers = parser.add_subparsers(dest="command")

# parse
p = subparsers.add_parser("parse", help="Parse log file and output normalized events")
p.add_argument("logfile", type=str, help="Path to log file")


# stats
p = subparsers.add_parser("stats", help="Show format and level distribution statistics")
p.add_argument("logfile", type=str, help="Path to log file")

args = parser.parse_args()

try:
    if args.command == "parse":
        cmd_parse(args)
    elif args.command == "stats":
        cmd_stats(args)
    else:
        parser.print_help()
except FileNotFoundError as e:
    print(f"错误: {e}", file=sys.stderr)
    sys.exit(1)
except ValueError as e:
    print(f"错误: {e}", file=sys.stderr)
    sys.exit(1)
