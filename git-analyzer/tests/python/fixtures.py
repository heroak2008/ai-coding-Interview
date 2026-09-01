"""Trusted fixtures for the interviewer-side acceptance tests."""

import os
import shutil
import subprocess
import tempfile
from pathlib import Path


class TempRepo:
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
        subprocess.run(["git", "init"], capture_output=True, check=True)
        subprocess.run(
            ["git", "config", "user.name", "Alice"],
            capture_output=True,
            check=True,
        )
        subprocess.run(
            ["git", "config", "user.email", "alice@example.com"],
            capture_output=True,
            check=True,
        )

        for index in range(3):
            path = self.tmpdir / f"src/module_{index}.py"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(f"# Module {index}\nprint('hello')\n")
            subprocess.run(["git", "add", "."], capture_output=True, check=True)
            date = f"2025-03-0{index + 1}T10:00:00"
            env = {**os.environ, "GIT_COMMITTER_DATE": date}
            subprocess.run(
                ["git", "commit", "-m", f"Add module_{index}.py", "--date", date],
                capture_output=True,
                check=True,
                env=env,
            )

        subprocess.run(
            ["git", "config", "user.name", "Bob"],
            capture_output=True,
            check=True,
        )
        subprocess.run(
            ["git", "config", "user.email", "bob@example.com"],
            capture_output=True,
            check=True,
        )
        for index in range(2):
            path = self.tmpdir / f"docs/doc_{index}.md"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(f"# Doc {index}\nContent here\n")
            subprocess.run(["git", "add", "."], capture_output=True, check=True)
            date = f"2025-03-0{index + 4}T10:00:00"
            env = {**os.environ, "GIT_COMMITTER_DATE": date}
            subprocess.run(
                ["git", "commit", "-m", f"Add doc_{index}.md", "--date", date],
                capture_output=True,
                check=True,
                env=env,
            )
        return self

    def __exit__(self, *args):
        os.chdir(self.original_cwd)
        shutil.rmtree(self.tmpdir, ignore_errors=True)
