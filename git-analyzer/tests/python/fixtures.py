"""Trusted fixtures for the interviewer-side acceptance tests."""

import os
import shutil
import subprocess
import tempfile
from pathlib import Path


class TempRepo:
    """确定性 git 仓库夹具。

    通过固定脚本（依序执行 git init/config/add/commit/merge）生成
    8 个提交、7 个被跟踪文件。作者名/邮箱、GIT_AUTHOR_DATE /
    GIT_COMMITTER_DATE、文件名与提交消息全部固定，统计输出可逐字段断言：

    === 提交历史（本地时间 10:00，日期全部落在奇数日） ===
      2025-03-01  Alice  Add module_0.py   (src/module_0.py)
      2025-03-03  Alice  Add module_1.py   (src/module_1.py)
      2025-03-05  Alice  Add module_2.py   (src/module_2.py)
      2025-03-07  Bob    Add doc_0.md      (docs/doc_0.md)
      2025-03-09  Bob    Add doc_1.md      (docs/doc_1.md)   <- 分叉点
      2025-03-11  Carol  Add notes.md      (notes.md，feature/notes 分支)
      2025-03-13  Bob    Add doc_2.md      (docs/doc_2.md，主分支)
      2025-03-15  Alice  Merge branch 'feature/notes'  (--no-ff merge 提交)

    === 期望统计 ===
      total_commits（含 merge）  = 8
      作者提交数（不含 merge）    = Alice 3 / Bob 3 / Carol 1
      total_authors / total_files = 3 / 7
      时间窗 --since 2025-03-06 --until 2025-03-12 = Add doc_1.md + Add notes.md

    注 1：提交日期全落在奇数日，验收所用时间窗边界（偶数日）当天没有任何
    提交，规避 git approxidate 对纯日期参数补全"当前时刻"导致的非确定性。
    注 2：merge 提交由 Alice 创建——作者提交数统计若把 merge 计入，
    Alice 会由 3 变为 4，构成暴露用例的判定信号。
    """

    def __init__(self):
        self.tmpdir = Path(tempfile.mkdtemp(prefix="git_analyzer_test_"))
        self.original_cwd = os.getcwd()
        self.expected = {
            "total_commits": 8,          # rev-list --count HEAD（含 merge）
            "total_commits_no_merge": 7,
            "total_authors": 3,
            "total_files": 7,
            "alice_commits": 3,          # 不含 merge 提交
            "bob_commits": 3,
            "carol_commits": 1,
        }

    # ------------------------------------------------------------------
    # 内部工具
    # ------------------------------------------------------------------
    def _git(self, args: list[str], date: str | None = None):
        """在临时仓库内执行 git 命令；给定 date 时固定作者/提交者时间戳。"""
        env = {**os.environ}
        if date is not None:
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

    # ------------------------------------------------------------------
    # 上下文管理
    # ------------------------------------------------------------------
    def __enter__(self):
        os.chdir(self.tmpdir)
        self._git(["init"])
        # 关闭全局配置可能引入的非确定性（签名、自定义 hooks）
        self._git(["config", "commit.gpgsign", "false"])
        self._git(["config", "core.hooksPath", ".git/hooks"])
        # 默认分支名因 git 版本/全局配置而异，动态探测后回切
        main_branch = subprocess.run(
            ["git", "symbolic-ref", "--short", "HEAD"],
            cwd=str(self.tmpdir),
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()

        # 主分支：Alice 3 个功能提交 + Bob 2 个文档提交
        self._commit("Alice", "alice@example.com",
                     "src/module_0.py", "Add module_0.py", "2025-03-01T10:00:00")
        self._commit("Alice", "alice@example.com",
                     "src/module_1.py", "Add module_1.py", "2025-03-03T10:00:00")
        self._commit("Alice", "alice@example.com",
                     "src/module_2.py", "Add module_2.py", "2025-03-05T10:00:00")
        self._commit("Bob", "bob@example.com",
                     "docs/doc_0.md", "Add doc_0.md", "2025-03-07T10:00:00")
        self._commit("Bob", "bob@example.com",
                     "docs/doc_1.md", "Add doc_1.md", "2025-03-09T10:00:00")

        # 特性分支：Carol 1 个提交
        self._git(["checkout", "-b", "feature/notes"])
        self._commit("Carol", "carol@example.com",
                     "notes.md", "Add notes.md", "2025-03-11T10:00:00")

        # 主分支：Bob 再 1 个提交，随后由 Alice --no-ff 合入特性分支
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
