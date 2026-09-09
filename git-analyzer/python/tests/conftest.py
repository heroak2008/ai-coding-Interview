"""测试辅助工具

提供临时 git 仓库创建函数，用于测试各个命令的输出。
"""

import os
import shutil
import subprocess
import tempfile
from pathlib import Path


class TempRepo:
    """Context manager that creates a temp git repo with known history.

    通过固定脚本（git init/config/add/commit/merge）生成确定性历史：
    8 个提交、7 个文件、3 位作者（Alice 3 / Bob 3 / Carol 1，
    另有 1 个由 Alice 创建的 --no-ff merge 提交，共 8 个提交）。

      2025-03-01  Alice  Add module_0.py   (src/module_0.py)
      2025-03-03  Alice  Add module_1.py   (src/module_1.py)
      2025-03-05  Alice  Add module_2.py   (src/module_2.py)
      2025-03-07  Bob    Add doc_0.md      (docs/doc_0.md)
      2025-03-09  Bob    Add doc_1.md      (docs/doc_1.md)   <- 分叉点
      2025-03-11  Carol  Add notes.md      (notes.md，feature/notes 分支)
      2025-03-13  Bob    Add doc_2.md      (docs/doc_2.md，主分支)
      2025-03-15  Alice  Merge branch 'feature/notes'  (--no-ff merge 提交)
    """

    def __init__(self):
        self.tmpdir = Path(tempfile.mkdtemp(prefix="git_analyzer_test_"))
        self.original_cwd = os.getcwd()
        self.expected = {
            "total_commits": 8,          # 含 merge 提交
            "total_commits_no_merge": 7,
            "total_authors": 3,
            "total_files": 7,
            "alice_commits": 3,          # 不含 merge 提交
            "bob_commits": 3,
            "carol_commits": 1,
        }

    def _git(self, args: list[str], date: str | None = None):
        """在临时仓库内执行 git 命令；给定 date 时固定作者/提交者时间戳。"""
        env = {**os.environ}
        if date is not None:
            # --date 只设 author date；git log --since/--until 按 committer date
            # 过滤，因此必须同时设置 GIT_COMMITTER_DATE，否则日期过滤测试
            # 行为不可预期
            env["GIT_AUTHOR_DATE"] = date
            env["GIT_COMMITTER_DATE"] = date
        subprocess.run(
            ["git", *args],
            cwd=str(self.tmpdir),
            capture_output=True,
            check=True,
            env=env,
        )

    def _commit(self, name: str, email: str, rel: str, message: str, date: str):
        """以固定作者与时间戳创建一个提交。"""
        self._git(["config", "user.name", name])
        self._git(["config", "user.email", email])
        path = self.tmpdir / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"# {message}\n", encoding="utf-8")
        self._git(["add", "."])
        self._git(["commit", "-m", message], date=date)

    def __enter__(self):
        os.chdir(self.tmpdir)
        self._git(["init"])
        self._git(["config", "commit.gpgsign", "false"])
        # 默认分支名因 git 版本/全局配置而异，动态探测后回切
        main_branch = subprocess.run(
            ["git", "symbolic-ref", "--short", "HEAD"],
            cwd=str(self.tmpdir),
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()

        # Alice creates 3 commits on 3 files
        self._commit("Alice", "alice@example.com",
                     "src/module_0.py", "Add module_0.py", "2025-03-01T10:00:00")
        self._commit("Alice", "alice@example.com",
                     "src/module_1.py", "Add module_1.py", "2025-03-03T10:00:00")
        self._commit("Alice", "alice@example.com",
                     "src/module_2.py", "Add module_2.py", "2025-03-05T10:00:00")
        # Bob creates 2 commits on 2 files
        self._commit("Bob", "bob@example.com",
                     "docs/doc_0.md", "Add doc_0.md", "2025-03-07T10:00:00")
        self._commit("Bob", "bob@example.com",
                     "docs/doc_1.md", "Add doc_1.md", "2025-03-09T10:00:00")
        # feature branch: Carol 1 commit
        self._git(["checkout", "-b", "feature/notes"])
        self._commit("Carol", "carol@example.com",
                     "notes.md", "Add notes.md", "2025-03-11T10:00:00")
        # main branch: Bob 1 more commit, then Alice merges --no-ff
        self._git(["checkout", main_branch])
        self._commit("Bob", "bob@example.com",
                     "docs/doc_2.md", "Add doc_2.md", "2025-03-13T10:00:00")
        self._git(["config", "user.name", "Alice"])
        self._git(["config", "user.email", "alice@example.com"])
        self._git(
            ["merge", "--no-ff", "feature/notes",
             "-m", "Merge branch 'feature/notes'"],
            date="2025-03-15T10:00:00",
        )
        return self

    def __exit__(self, *args):
        os.chdir(self.original_cwd)
        shutil.rmtree(self.tmpdir, ignore_errors=True)
