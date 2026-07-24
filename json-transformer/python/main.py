"""json-transformer — JSON 转换命令行工具"""

import argparse
import sys

from commands.transform import cmd_filter, cmd_flatten, cmd_merge, cmd_select


parser = argparse.ArgumentParser(
    prog="json-transformer",
    description="JSON data transformer and query tool",
)

subparsers = parser.add_subparsers(dest="command")

# select
p = subparsers.add_parser("select", help="Select fields from JSON")
p.add_argument("file", type=str, help="Path to JSON file")
p.add_argument("--fields", type=str, required=True, help="Comma-separated field names (supports dot notation)")

# filter
p = subparsers.add_parser("filter", help="Filter JSON array by conditions")
p.add_argument("file", type=str, help="Path to JSON file")
p.add_argument("--where", type=str, required=True, help='Filter conditions, e.g. "status=active,age!=0"')

# flatten
p = subparsers.add_parser("flatten", help="Flatten nested JSON objects")
p.add_argument("file", type=str, help="Path to JSON file")
p.add_argument("--separator", type=str, default=".", help="Key separator (default: .)")
p.add_argument("--max-depth", type=int, default=None, help="Max depth to flatten")

# merge
p = subparsers.add_parser("merge", help="Merge two JSON files")
p.add_argument("file1", type=str, help="Path to first JSON file")
p.add_argument("file2", type=str, help="Path to second JSON file")

args = parser.parse_args()

try:
    if args.command == "select":
        cmd_select(args)
    elif args.command == "filter":
        cmd_filter(args)
    elif args.command == "flatten":
        cmd_flatten(args)
    elif args.command == "merge":
        cmd_merge(args)
    else:
        parser.print_help()
except (FileNotFoundError, ValueError) as e:
    print(f"错误: {e}", file=sys.stderr)
    sys.exit(1)