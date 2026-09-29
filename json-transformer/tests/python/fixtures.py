"""Trusted fixtures for the interviewer-side acceptance tests."""

import json
import shutil
import tempfile
from pathlib import Path

# select/filter 用例数据：Diana 的 age 是字符串 "25"，
# 与 Bob 的 int 25 构成类型推断的区分样本。
USERS = [
    {"name": "Alice", "age": 30, "status": "active"},
    {"name": "Bob", "age": 25, "status": "inactive"},
    {"name": "Charlie", "age": 35, "status": "active"},
    {"name": "Diana", "age": "25", "status": "active"},
]

# select 嵌套路径用例数据
NESTED = {
    "user": {
        "name": "Alice",
        "address": {"city": "Beijing", "zip": "100000"},
    },
    "active": True,
}

# flatten 用例数据：全展开得到 outer.middle.leaf / top 两个键
DEEP = {
    "outer": {"middle": {"leaf": "deep-value"}},
    "top": "top-value",
}

# merge 用例数据：db 为嵌套 dict，用于暴露递归合并行为
MERGE_BASE = {
    "app": "base-app",
    "db": {"host": "base-host", "port": 5432},
    "keep": "kept-from-file1",
}

MERGE_OVERRIDE = {
    "db": {"host": "prod-host"},
    "extra": "added-from-file2",
}


class TempJSON:
    """在临时目录中写入字面量 JSON 数据供 CLI 用例使用。"""

    def __init__(self):
        self.tmpdir = Path(tempfile.mkdtemp(prefix="json_transformer_test_"))

    def write(self, name: str, data) -> Path:
        path = self.tmpdir / name
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        return path

    def missing_path(self, name: str = "no-such-file.json") -> Path:
        return self.tmpdir / name

    def __enter__(self):
        return self

    def __exit__(self, *args):
        shutil.rmtree(self.tmpdir, ignore_errors=True)
