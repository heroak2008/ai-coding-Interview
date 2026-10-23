"""CSV 数据加载层

封装 CSV 文件读取逻辑。load() 已完整实现，无需修改。
detect_duplicates() 为 L3 骨架方法，需候选人按 L3 验收标准完整实现。
"""

import csv
import math
from collections import defaultdict
from pathlib import Path

from models.expense import Expense


class CsvLoader:
    """CSV 数据加载器"""

    def __init__(self, file_path: str):
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"CSV file not found: {file_path}")
        self._path = path

    def load(self) -> list[Expense]:
        """加载 CSV 文件并返回消费记录列表。"""
        expenses = []
        with open(self._path, "r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                try:
                    amount = float(row.get("amount", ""))
                    if not math.isfinite(amount):
                        continue
                    expense = Expense(
                        id=row.get("id", ""),
                        date=row.get("date", ""),
                        amount=amount,
                        category=row.get("category", ""),
                        description=row.get("description", ""),
                        payment_method=row.get("paymentMethod", ""),
                    )
                    expenses.append(expense)
                except (ValueError, KeyError, TypeError):
                    continue
        return expenses

    @staticmethod
    def detect_duplicates(expenses: list[Expense]) -> list[dict]:
        """检测重复消费记录（L3 需候选人实现）。

        判定条件：同金额 + 同分类 + 同日。
        返回重复组列表，每项含 amount, category, date, count, ids。
        按 count 降序排列，count 相同时按 date 升序排列（L3 验收标准第 2 条）。
        """
        # TODO: 候选人按 L3 验收标准实现重复检测逻辑
        return []
