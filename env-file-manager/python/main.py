"""env-file-manager — 环境变量管理命令行工具"""

import argparse
import sys

from commands.env import cmd_diff, cmd_merge, cmd_parse, cmd_validate


parser = argparse.ArgumentParser(
    prog="env-file-manager",
    description="Manage and compare .env files",
)

subparsers = parser.add_subparsers(dest="command")

# parse
p = subparsers.add_parser("parse", help="Parse .env file into structured entries")
p.add_argument("file", type=str, help="Path to .env file")

# diff
p = subparsers.add_parser("diff", help="Compare two .env files")
p.add_argument("file1", type=str, help="Path to first .env file")
p.add_argument("file2", type=str, help="Path to second .env file")

# merge
p = subparsers.add_parser("merge", help="Merge two .env files")
p.add_argument("file1", type=str, help="Path to first .env file (base)")
p.add_argument("file2", type=str, help="Path to second .env file (override)")
p.add_argument("--strategy", choices=["overwrite", "skip"], default="overwrite", help="Merge strategy (default: overwrite)")

# validate
p = subparsers.add_parser("validate", help="Validate .env file format")
p.add_argument("file", type=str, help="Path to .env file")

args = parser.parse_args()

try:
    if args.command == "parse":
        cmd_parse(args)
    elif args.command == "diff":
        cmd_diff(args)
    elif args.command == "merge":
        cmd_merge(args)
    elif args.command == "validate":
        cmd_validate(args)
    else:
        parser.print_help()
except (FileNotFoundError, ValueError) as e:
    print(f"错误: {e}", file=sys.stderr)
    sys.exit(1)