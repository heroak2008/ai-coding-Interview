"""测试辅助工具

提供临时 CSV 文件创建函数，用于测试各个命令的输出。
"""

import csv
import os
import shutil
import tempfile
from pathlib import Path


class TempCSV:
    """Context manager that creates a temp CSV file with 5 rows.

    Creates a file with columns: name, age, city, score
    Data rows:
      Alice    30  Beijing     85
      Bob      25  Shanghai    92
      Charlie  35  Beijing     78
      Diana    28  Guangzhou   88
      Eve      22  Shanghai    95
    """

    def __init__(self):
        self.tmpdir = Path(tempfile.mkdtemp(prefix="csv_query_test_"))
        self.csv_path = self.tmpdir / "test.csv"
        self.columns = ["name", "age", "city", "score"]
        self.rows = [
            {"name": "Alice",   "age": "30", "city": "Beijing",    "score": "85"},
            {"name": "Bob",     "age": "25", "city": "Shanghai",   "score": "92"},
            {"name": "Charlie", "age": "35", "city": "Beijing",    "score": "78"},
            {"name": "Diana",   "age": "28", "city": "Guangzhou",  "score": "88"},
            {"name": "Eve",     "age": "22", "city": "Shanghai",   "score": "95"},
        ]

    def __enter__(self):
        with open(self.csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=self.columns)
            writer.writeheader()
            writer.writerows(self.rows)
        return self

    def __exit__(self, *args):
        shutil.rmtree(self.tmpdir, ignore_errors=True)
