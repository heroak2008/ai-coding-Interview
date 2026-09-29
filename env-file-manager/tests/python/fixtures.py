"""Trusted fixtures for the interviewer-side acceptance tests."""

import shutil
import tempfile
from pathlib import Path

# parse/merge 基础样本：含引号值、注释、空行
BASE_ENV = """\
# Base configuration
APP_NAME=MyApp
QUOTED="hello world"
SINGLE='single value'
# trailing comment
"""

# diff/merge 用样本：DB_HOST 改值，REDIS_URL 新增，APP_NAME 移除
PROD_ENV = """\
# Production configuration
DB_HOST=db.prod.example.com
DB_PORT=5432
REDIS_URL=redis://cache:6379
"""

# merge 冲突样本：同键不同值
MERGE_OVR_ENV = """\
DB_HOST=prod-host
ONLY_IN_OVERRIDE=yes
"""

# validate 非法样本：无等号行、空键名、重复键
INVALID_ENV = """\
# comment
GOOD_KEY=value
this line has no equals sign
=EMPTY_KEY
DUP_KEY=first
DUP_KEY=second
"""

# 空文件（边界）
EMPTY_ENV = ""


class TempEnv:
    """在临时目录中写入字面量 .env 数据供 CLI 用例使用。"""

    def __init__(self):
        self.tmpdir = Path(tempfile.mkdtemp(prefix="env_manager_test_"))

    def write(self, name: str, content: str) -> Path:
        path = self.tmpdir / name
        path.write_text(content, encoding="utf-8")
        return path

    def missing_path(self, name: str = "no-such.env") -> Path:
        return self.tmpdir / name

    def __enter__(self):
        return self

    def __exit__(self, *args):
        shutil.rmtree(self.tmpdir, ignore_errors=True)
