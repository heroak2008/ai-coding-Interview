"""CSV 数据加载层

封装 CSV 文件读取逻辑。已完整实现，无需修改。
"""

import csv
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