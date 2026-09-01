"""Trusted fixtures for the interviewer-side acceptance tests."""

import json
import shutil
import tempfile
from pathlib import Path


class TempTodoFile:
    def __init__(self, items: list | None = None):
        self.tmpdir = Path(tempfile.mkdtemp(prefix="todo_cli_test_"))
        self.file = self.tmpdir / "todos.json"
        self._items = items or []

    def __enter__(self):
        if self._items:
            self.file.write_text(
                json.dumps(self._items, ensure_ascii=False),
                encoding="utf-8",
            )
        return self

    def __exit__(self, *args):
        shutil.rmtree(self.tmpdir, ignore_errors=True)
