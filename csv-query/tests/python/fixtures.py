"""Trusted fixtures for the interviewer-side acceptance tests."""

import csv
import shutil
import tempfile
from pathlib import Path


class TempCSV:
    def __init__(self):
        self.tmpdir = Path(tempfile.mkdtemp(prefix="csv_query_test_"))
        self.csv_path = self.tmpdir / "test.csv"
        self.columns = ["name", "age", "city", "score"]
        self.rows = [
            {"name": "Alice", "age": "30", "city": "Beijing", "score": "85"},
            {"name": "Bob", "age": "25", "city": "Shanghai", "score": "92"},
            {"name": "Charlie", "age": "35", "city": "Beijing", "score": "78"},
            {"name": "Diana", "age": "28", "city": "Guangzhou", "score": "88"},
            {"name": "Eve", "age": "22", "city": "Shanghai", "score": "95"},
        ]

    def __enter__(self):
        with self.csv_path.open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=self.columns)
            writer.writeheader()
            writer.writerows(self.rows)
        return self

    def __exit__(self, *args):
        shutil.rmtree(self.tmpdir, ignore_errors=True)
