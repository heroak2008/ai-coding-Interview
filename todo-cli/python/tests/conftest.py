"""测试辅助工具

提供临时数据文件创建函数，用于测试各个命令的输出。
"""

import json
import tempfile
from pathlib import Path


class TempTodoFile:
    """Context manager that creates a temp todos.json data file.

    Usage:
        with TempTodoFile([{"id": 1, "title": "买牛奶", "done": False, "priority": "medium"}]) as tf:
            # tf.file is the Path to the temp data file; pass it via --file
    """

    def __init__(self, items: list | None = None):
        self.tmpdir = Path(tempfile.mkdtemp(prefix="todo_cli_test_"))
        self.file = self.tmpdir / "todos.json"
        self._items = items or []

    def __enter__(self):
        if self._items:
            with open(self.file, "w", encoding="utf-8") as f:
                json.dump(self._items, f, ensure_ascii=False)
        return self

    def __exit__(self, *args):
        import shutil
        shutil.rmtree(self.tmpdir, ignore_errors=True)
