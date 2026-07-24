"""syllabus-parser — 课程大纲解析命令行工具"""

import argparse
import sys

from commands.syllabus import cmd_parse, cmd_calendar, cmd_conflict, cmd_export


parser = argparse.ArgumentParser(
    prog="syllabus-parser",
    description="Syllabus parser CLI tool",
)

subparsers = parser.add_subparsers(dest="command")

# parse
p = subparsers.add_parser("parse", help="Parse syllabus file")
p.add_argument("--file", type=str, required=True, help="Path to syllabus file")
p.add_argument("--course", type=str, default="", help="Course name")

# calendar
p = subparsers.add_parser("calendar", help="Show calendar view")
p.add_argument("--course", type=str, default=None, help="Filter by course")

# conflict
p = subparsers.add_parser("conflict", help="Check deadline conflicts")

# export
p = subparsers.add_parser("export", help="Export structured data")
p.add_argument("--format", type=str, choices=["json", "csv"], default="json", help="Export format")

args = parser.parse_args()

try:
    if args.command == "parse":
        cmd_parse(args)
    elif args.command == "calendar":
        cmd_calendar(args)
    elif args.command == "conflict":
        cmd_conflict(args)
    elif args.command == "export":
        cmd_export(args)
    else:
        parser.print_help()
except ValueError as e:
    print(f"错误: {e}", file=sys.stderr)
    sys.exit(2)
except RuntimeError as e:
    print(f"错误: {e}", file=sys.stderr)
    sys.exit(1)