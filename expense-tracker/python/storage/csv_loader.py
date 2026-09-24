"""CSV 数据加载层

封装 CSV 文件读取逻辑。load() 已完整实现，无需修改。
detect_duplicates() 为 L3 预留骨架，排序逻辑需候选人按 L3 验收标准完善。
"""

import csv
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
        with open(self._path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                try:
                    expense = Expense(
                        id=row.get("id", ""),
                        date=row.get("date", ""),
                        amount=float(row.get("amount", 0)),
                        category=row.get("category", ""),
                        description=row.get("description", ""),
                        payment_method=row.get("paymentMethod", ""),
                    )
                    expenses.append(expense)
                except (ValueError, KeyError):
                    continue
        return expenses

    @staticmethod
    def detect_duplicates(expenses: list[Expense]) -> list[dict]:
        """检测重复消费记录。

        判定条件：同金额 + 同分类 + 同日。
        返回重复组列表，每项含 amount, category, date, count, ids。
        按 count 降序排列，count 相同时按 date 升序排列（L3 验收标准第 2 条）。
        """
        groups: dict[tuple, list[str]] = defaultdict(list)
        for e in expenses:
            key = (round(e.amount, 2), e.category, e.date)
            groups[key].append(e.id)

        duplicates = []
        for (amount, category, date), ids in groups.items():
            if len(ids) > 1:
                duplicates.append({
                    "amount": amount,
                    "category": category,
                    "date": date,
                    "count": len(ids),
                    "ids": ids,
                })

        duplicates.sort(key=lambda d: -d["count"])
        return duplicates