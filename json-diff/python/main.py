"""json-diff — JSON 深度对比命令行工具"""

import argparse
import sys

from commands.diff import cmd_diff, cmd_keys, cmd_summary, cmd_strict


parser = argparse.ArgumentParser(
    prog="json-diff",
    description="Deep JSON comparison tool",
)

subparsers = parser.add_subparsers(dest="command")

# diff
p = subparsers.add_parser("diff", help="Deep comparison of two JSON files")
p.add_argument("file1", type=str, help="First JSON file")
p.add_argument("file2", type=str, help="Second JSON file")
p.add_argument("--arrays", action="store_true", help="Compare arrays element-by-element (F5)")
p.add_argument("--ignore-keys", type=str, default=None, help="Comma-separated keys to ignore (F8)")

# keys
p = subparsers.add_parser("keys", help="Compare top-level keys of two JSON files")
p.add_argument("file1", type=str, help="First JSON file")
p.add_argument("file2", type=str, help="Second JSON file")
p.add_argument("--deep", action="store_true", help="Compare nested key paths recursively (F7)")

# summary
p = subparsers.add_parser("summary", help="Summary of differences between two JSON files")
p.add_argument("file1", type=str, help="First JSON file")
p.add_argument("file2", type=str, help="Second JSON file")
p.add_argument("--format", type=str, default="text", choices=["text", "json"], help="Output format (F6)")

# strict
p = subparsers.add_parser("strict", help="Type-strict comparison of two JSON files")
p.add_argument("file1", type=str, help="First JSON file")
p.add_argument("file2", type=str, help="Second JSON file")

args = parser.parse_args()

try:
    if args.command == "diff":
        cmd_diff(args)
    elif args.command == "keys":
        cmd_keys(args)
    elif args.command == "summary":
        cmd_summary(args)
    elif args.command == "strict":
        cmd_strict(args)
    else:
        parser.print_help()
except (FileNotFoundError, ValueError) as e:
    print(f"错误: {e}", file=sys.stderr)
    sys.exit(1)
