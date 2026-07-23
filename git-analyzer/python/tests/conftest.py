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
    
    Creates 5 commits by 2 authors (Alice: 3, Bob: 2) across 5 files.
    """

    def __init__(self):
        self.tmpdir = Path(tempfile.mkdtemp(prefix="git_analyzer_test_"))
        self.original_cwd = os.getcwd()
        self.expected = {
            "total_commits": 5,
            "total_authors": 2,
            "total_files": 5,
            "alice_commits": 3,
            "bob_commits": 2,
        }

    def __enter__(self):
        os.chdir(self.tmpdir)
        subprocess.run(
            ["git", "init"], capture_output=True, check=True
        )
        subprocess.run(
            ["git", "config", "user.name", "Alice"],
            capture_output=True, check=True,
        )
        subprocess.run(
            ["git", "config", "user.email", "alice@example.com"],
            capture_output=True, check=True,
        )

        # Alice creates 3 commits on 3 files
        for i in range(3):
            f = self.tmpdir / f"src/module_{i}.py"
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(f"# Module {i}\nprint('hello')\n")
            subprocess.run(
                ["git", "add", "."], capture_output=True, check=True
            )
            # --date 只设 author date；git log --since/--until 按 committer date
            # 过滤，因此必须同时设置 GIT_COMMITTER_DATE，否则日期过滤测试
            # 行为不可预期
            date = f"2025-03-0{i+1}T10:00:00"
            env = {**os.environ, "GIT_COMMITTER_DATE": date}
            subprocess.run(
                [
                    "git", "commit", "-m", f"Add module_{i}.py",
                    "--date", date,
                ],
                capture_output=True, check=True, env=env,
            )

        # Bob creates 2 commits on 2 files
        subprocess.run(
            ["git", "config", "user.name", "Bob"],
            capture_output=True, check=True,
        )
        subprocess.run(
            ["git", "config", "user.email", "bob@example.com"],
            capture_output=True, check=True,
        )
        for i in range(2):
            f = self.tmpdir / f"docs/doc_{i}.md"
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(f"# Doc {i}\nContent here\n")
            subprocess.run(
                ["git", "add", "."], capture_output=True, check=True
            )
            date = f"2025-03-0{i+4}T10:00:00"
            env = {**os.environ, "GIT_COMMITTER_DATE": date}
            subprocess.run(
                [
                    "git", "commit", "-m", f"Add doc_{i}.md",
                    "--date", date,
                ],
                capture_output=True, check=True, env=env,
            )

        return self

    def __exit__(self, *args):
        os.chdir(self.original_cwd)
        shutil.rmtree(self.tmpdir, ignore_errors=True)
