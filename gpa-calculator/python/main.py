"""gpa-calculator — GPA 计算命令行工具"""

import argparse
import sys

from commands.gpa import cmd_calc, cmd_detail, cmd_predict, cmd_rank
from storage.gpastore import GPAStore


parser = argparse.ArgumentParser(
    prog="gpa-calculator",
    description="GPA calculator CLI tool",
)
parser.add_argument("--db", type=str, default=None, help="持久化文件路径 (JSON)")

subparsers = parser.add_subparsers(dest="command")

# calc
p = subparsers.add_parser("calc", help="Calculate GPA")
p.add_argument("--semester", type=str, default=None, help="Filter by semester")

# detail
p = subparsers.add_parser("detail", help="Show course details")
p.add_argument("--semester", type=str, default=None, help="Filter by semester")

# predict
p = subparsers.add_parser("predict", help="Predict GPA with planned courses")
p.add_argument("--plan", type=str, required=True,
               help="Planned courses as name:credits:grade pairs, comma-separated")

# rank
p = subparsers.add_parser("rank", help="Rank semesters by GPA")

args = parser.parse_args()

import commands.gpa as cg
if args.db:
    try:
        persistent_store = GPAStore(db_path=args.db)
    except RuntimeError as e:
        print(f"错误: {e}", file=sys.stderr)
        sys.exit(1)
    cg.store = persistent_store

try:
    if args.command == "calc":
        cg.cmd_calc(args)
    elif args.command == "detail":
        cg.cmd_detail(args)
    elif args.command == "predict":
        cg.cmd_predict(args)
    elif args.command == "rank":
        cg.cmd_rank(args)
    else:
        parser.print_help()
except ValueError as e:
    print(f"错误: {e}", file=sys.stderr)
    sys.exit(2)

