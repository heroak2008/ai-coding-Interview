"""schedule-checker — 日程冲突检测命令行工具"""

import argparse
import sys

from commands.schedule import cmd_check, cmd_add, cmd_free, cmd_week


parser = argparse.ArgumentParser(
    prog="schedule-checker",
    description="Schedule conflict detection CLI tool",
)

subparsers = parser.add_subparsers(dest="command")

# check
p = subparsers.add_parser("check", help="Check time conflict")
p.add_argument("--date", type=str, required=True, help="Date (YYYY-MM-DD)")
p.add_argument("--start", type=str, required=True, help="Start time (HH:MM)")
p.add_argument("--end", type=str, required=True, help="End time (HH:MM)")

# add
p = subparsers.add_parser("add", help="Add a schedule")
p.add_argument("--title", type=str, required=True, help="Schedule title")
p.add_argument("--date", type=str, required=True, help="Date (YYYY-MM-DD)")
p.add_argument("--start", type=str, required=True, help="Start time (HH:MM)")
p.add_argument("--end", type=str, required=True, help="End time (HH:MM)")
p.add_argument("--location", type=str, default="", help="Location")

# free
p = subparsers.add_parser("free", help="Find free time slots")
p.add_argument("--date", type=str, required=True, help="Date (YYYY-MM-DD)")

# week
p = subparsers.add_parser("week", help="Show this week's schedule")

args = parser.parse_args()

try:
    if args.command == "check":
        cmd_check(args)
    elif args.command == "add":
        cmd_add(args)
    elif args.command == "free":
        cmd_free(args)
    elif args.command == "week":
        cmd_week(args)
    else:
        parser.print_help()
except ValueError as e:
    print(f"错误: {e}", file=sys.stderr)
    sys.exit(2)
except RuntimeError as e:
    print(f"错误: {e}", file=sys.stderr)
    sys.exit(1)