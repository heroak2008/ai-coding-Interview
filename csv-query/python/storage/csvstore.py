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


# 全局存储实例（延迟初始化，避免导入时无数据导致问题）
_store_instance: CsvStore | None = None


def __getattr__(name):
    global _store_instance
    if name == "store":
        if _store_instance is None:
            _store_instance = CsvStore()
        return _store_instance
    raise AttributeError(f"module '{__name__}' has no attribute '{name}'")
