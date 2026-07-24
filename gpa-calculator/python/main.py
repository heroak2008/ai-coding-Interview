"""gpa-calculator — GPA 计算命令行工具"""

import argparse
import sys

from commands.gpa import cmd_calc, cmd_detail, cmd_predict, cmd_rank


parser = argparse.ArgumentParser(
    prog="gpa-calculator",
    description="GPA calculator CLI tool",
)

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

try:
    if args.command == "calc":
        cmd_calc(args)
    elif args.command == "detail":
        cmd_detail(args)
    elif args.command == "predict":
        cmd_predict(args)
    elif args.command == "rank":
        cmd_rank(args)
    else:
        parser.print_help()
except ValueError as e:
    print(f"错误: {e}", file=sys.stderr)
    sys.exit(2)
except RuntimeError as e:
    print(f"错误: {e}", file=sys.stderr)
    sys.exit(1)