"""expense-tracker — 记账分析命令行工具。

基线入口已完整实现。候选人需按 L1/L2/L3 扩展命令行参数。
"""

import argparse
import json
import sys

from storage.csv_loader import CsvLoader
from services.analyzer import analyze


parser = argparse.ArgumentParser(
    prog="expense-tracker",
    description="Expense tracker and analyzer",
)

parser.add_argument("command", choices=["analyze"], help="Command to run")
parser.add_argument("--input", type=str, required=True, help="Path to CSV expense file")

args = parser.parse_args()

try:
    if args.command == "analyze":
        loader = CsvLoader(args.input)
        expenses = loader.load()
        result = analyze(expenses)
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        parser.print_help()
except (FileNotFoundError, ValueError) as e:
    print(f"错误: {e}", file=sys.stderr)
    sys.exit(1)