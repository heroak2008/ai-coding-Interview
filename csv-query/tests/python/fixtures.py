"""Trusted fixtures for the interviewer-side acceptance tests."""

import csv
import shutil
import tempfile
from pathlib import Path


class TempCSV:
    """创建包含 8 行测试数据的临时 CSV 文件。

    数值列（age/score）刻意混合一位数、两位数、三位数：
    score 含 9 / 100 / 105，字符串序（"100" < "105" < "9" < "95" ...）
    与数值序不同，用于区分字典序与数值序两种实现。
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
            {"name": "Frank",   "age": "8",  "city": "Beijing",    "score": "100"},
            {"name": "Grace",   "age": "41", "city": "Guangzhou",  "score": "9"},
            {"name": "Henry",   "age": "19", "city": "Shenzhen",   "score": "105"},
        ]

    def __enter__(self):
        with self.csv_path.open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=self.columns)
            writer.writeheader()
            writer.writerows(self.rows)
        return self

    def __exit__(self, *args):
        shutil.rmtree(self.tmpdir, ignore_errors=True)
