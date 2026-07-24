"""habit-tracker — 习惯打卡命令行工具"""

import argparse
import sys

from commands.habit import cmd_add, cmd_checkin, cmd_streak, cmd_report


parser = argparse.ArgumentParser(
    prog="habit-tracker",
    description="Habit tracking CLI tool",
)

subparsers = parser.add_subparsers(dest="command")

# add
p = subparsers.add_parser("add", help="Add a new habit")
p.add_argument("--name", type=str, required=True, help="Habit name")
p.add_argument("--target", type=int, required=True, help="Target days")

# checkin
p = subparsers.add_parser("checkin", help="Check in for a habit")
p.add_argument("--habit", type=str, required=True, help="Habit name")
p.add_argument("--date", type=str, default=None, help="Date (YYYY-MM-DD)")
p.add_argument("--note", type=str, default="", help="Optional note")

# streak
p = subparsers.add_parser("streak", help="Show streak days")
p.add_argument("--habit", type=str, default=None, help="Habit name (omit for all)")

# report
p = subparsers.add_parser("report", help="Show statistics report")
p.add_argument("--period", type=str, choices=["week", "month"], default="week",
               help="Report period: week (default) or month")

args = parser.parse_args()

try:
    if args.command == "add":
        cmd_add(args)
    elif args.command == "checkin":
        cmd_checkin(args)
    elif args.command == "streak":
        cmd_streak(args)
    elif args.command == "report":
        cmd_report(args)
    else:
        parser.print_help()
except ValueError as e:
    print(f"错误: {e}", file=sys.stderr)
    sys.exit(2)
except RuntimeError as e:
    print(f"错误: {e}", file=sys.stderr)
    sys.exit(1)