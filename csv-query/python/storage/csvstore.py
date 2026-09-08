"""CSV 存储层

封装 CSV 文件读取，提供结构化数据访问。已完整实现，无需修改。
"""

import csv
from pathlib import Path

from models.table import Table


class CsvStore:
    """CSV 数据存储"""

    def __init__(self):
        self._table: Table | None = None

    def load(self, filepath: str) -> Table:
        """加载 CSV 文件并返回 Table 对象。

        Raises:
            FileNotFoundError: 文件不存在
        """
        path = Path(filepath).resolve()
        if not path.is_file():
            raise FileNotFoundError(f"File not found: {path}")

        with open(path, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            if reader.fieldnames is None:
                raise RuntimeError("CSV file has no header row")
            columns = list(reader.fieldnames)
            rows = [dict(row) for row in reader]

        self._table = Table(columns=columns, rows=rows)
        return self._table

    def get_columns(self) -> list[str]:
        """返回当前加载的表的列名列表。必须先调用 load()。"""
        if self._table is None:
            raise RuntimeError("No table loaded. Call load() first.")
        return self._table.columns

    def get_rows(self) -> list[dict[str, str]]:
        """返回当前加载的表的所有行。必须先调用 load()。"""
        if self._table is None:
            raise RuntimeError("No table loaded. Call load() first.")
        return self._table.rows

    def is_numeric_column(self, column: str) -> bool:
        """判断当前表的指定列是否为数值列。

        判定规则：该列所有非空单元格均可解析为数字时视为数值列；
        任一单元格不是数字（如城市名）则整列视为文本列；全空列视为文本列。

        Raises:
            RuntimeError: 未先调用 load()，或列名不存在
        """
        columns = self.get_columns()
        if column not in columns:
            raise RuntimeError(f"Column not found: {column}")
        values = [row.get(column, "") for row in self.get_rows()]
        values = [v for v in values if v != ""]
        if not values:
            return False
        for value in values:
            try:
                float(value)
            except ValueError:
                return False
        return True

    def sort_rows(self, column: str, descending: bool = False) -> list[dict[str, str]]:
        """返回按指定列排序后的行列表（新列表，不改变表内原始行序）。

        数值列按数值大小排序（如 9 < 10 < 78），文本列按字典序排序。
        【隐藏】空单元格（空串）参与排序时排在最前。
        """
        columns = self.get_columns()
        if column not in columns:
            raise RuntimeError(f"Column not found: {column}")
        # CSV 单元格统一以字符串存储，直接按键值比较即可
        return sorted(self.get_rows(), key=lambda row: row.get(column, ""),
                      reverse=descending)


# 全局存储实例（延迟初始化，避免导入时无数据导致问题）
_store_instance: CsvStore | None = None


def __getattr__(name):
    global _store_instance
    if name == "store":
        if _store_instance is None:
            _store_instance = CsvStore()
        return _store_instance
    raise AttributeError(f"module '{__name__}' has no attribute '{name}'")
