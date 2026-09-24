"""csv-query — CSV 查询命令行工具"""

import argparse
import sys

from commands.query import (
    cmd_aggregate,
    cmd_filter,
    cmd_group,
    cmd_select,
    cmd_sort,
    cmd_stats,
)


parser = argparse.ArgumentParser(
    prog="csv-query",
    description="CSV query tool with SQL-like subcommands",
)

subparsers = parser.add_subparsers(dest="command")

# select
p = subparsers.add_parser("select", help="Select columns from CSV")
p.add_argument("--csv", type=str, required=True, help="Path to CSV file")
p.add_argument("--columns", type=str, required=True,
               help="Comma-separated column names to select")

# filter
p = subparsers.add_parser("filter", help="Filter rows with conditions")
p.add_argument("--csv", type=str, required=True, help="Path to CSV file")
p.add_argument("--where", type=str, required=True,
               help="Filter conditions, e.g. 'col=val,col2>val2'")

# sort
p = subparsers.add_parser("sort", help="Sort rows by column")
p.add_argument("--csv", type=str, required=True, help="Path to CSV file")
p.add_argument("--by", type=str, required=True, help="Column name to sort by")
p.add_argument("--order", type=str, choices=["asc", "desc"], default="asc",
               help="Sort order: asc (default) or desc")

# stats
p = subparsers.add_parser("stats", help="Show column statistics")
p.add_argument("--csv", type=str, required=True, help="Path to CSV file")
p.add_argument("--column", type=str, default=None,
               help="Column to analyze (omit for all columns)")

# group
p = subparsers.add_parser("group", help="Group rows by column with aggregation")
p.add_argument("--csv", type=str, required=True, help="Path to CSV file")
p.add_argument("--by", type=str, required=True, help="Column name to group by")
p.add_argument("--agg", type=str, default=None,
               help="Numeric column to aggregate (mean/min/max per group)")

# aggregate
p = subparsers.add_parser("aggregate", help="Aggregate a numeric column")
p.add_argument("--csv", type=str, required=True, help="Path to CSV file")
p.add_argument("--column", type=str, required=True,
               help="Numeric column to aggregate")
p.add_argument("--op", type=str, required=True,
               choices=["avg", "sum", "count"],
               help="Aggregate operation: avg | sum | count")
p.add_argument("--group-by", type=str, default=None,
               help="Optional column to group rows before aggregating")

args = parser.parse_args()

try:
    if args.command == "select":
        cmd_select(args)
    elif args.command == "filter":
        cmd_filter(args)
    elif args.command == "sort":
        cmd_sort(args)
    elif args.command == "stats":
        cmd_stats(args)
    elif args.command == "group":
        cmd_group(args)
    elif args.command == "aggregate":
        cmd_aggregate(args)
    else:
        parser.print_help()
except RuntimeError as e:
    print(f"错误: {e}", file=sys.stderr)
    sys.exit(1)
