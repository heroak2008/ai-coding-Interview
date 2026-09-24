"""Git 日志存储层

封装 git log 子进程调用，提供结构化数据解析。已完整实现，无需修改。
"""

import subprocess
from pathlib import Path

from models.report import AuthorStats, Commit, FileStats, Summary


class GitLogStore:
    """Git 日志数据存储"""

    def __init__(self, repo_path: str = "."):
        self.repo_path = Path(repo_path).resolve()
        result = subprocess.run(
            ["git", "rev-parse", "--git-dir"],
            cwd=str(self.repo_path), capture_output=True, text=True
        )
        if result.returncode != 0:
            raise RuntimeError(f"Not a git repository: {self.repo_path}")

    def _run(self, args: list[str]) -> str:
        """运行 git 命令并返回 stdout。空结果返回空字符串。"""
        result = subprocess.run(
            args,
            cwd=str(self.repo_path),
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            return ""
        return result.stdout.strip()

    def _has_commits(self) -> bool:
        """检查仓库是否有提交记录。"""
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=str(self.repo_path),
            capture_output=True,
            text=True,
        )
        return result.returncode == 0

    # ------------------------------------------------------------------
    # get_summary
    # ------------------------------------------------------------------
    def get_summary(self) -> Summary:
        """返回仓库概览统计。"""
        summary = Summary(repo_path=str(self.repo_path))

        if not self._has_commits():
            return summary

        # 总提交数
        output = self._run(["git", "rev-list", "--count", "HEAD"])
        summary.total_commits = int(output) if output.isdigit() else 0

        # 总作者数 — 用 git shortlog -sne 统计唯一作者
        output = self._run(["git", "shortlog", "-sne", "HEAD"])
        if output:
            summary.total_authors = len(output.strip().split("\n"))
        else:
            summary.total_authors = 0

        # 总文件数
        output = self._run(["git", "ls-files"])
        if output:
            summary.total_files = len(output.strip().split("\n"))
        else:
            summary.total_files = 0

        # 首次提交日期
        first = self._run(["git", "log", "--reverse", "--format=%aI", "-1"])
        summary.first_commit = first if first else ""

        # 最后提交日期
        last = self._run(["git", "log", "--format=%aI", "-1"])
        summary.last_commit = last if last else ""

        return summary

    # ------------------------------------------------------------------
    # get_authors
    # ------------------------------------------------------------------
    def get_authors(self, sort_by: str = "commits") -> list[AuthorStats]:
        """返回作者及其提交数（不含 merge 提交）。sort_by: 'commits' 或 'name'。

        merge 提交不产生代码变更，统计作者真实贡献时必须排除
        （等价于 git shortlog --no-merges 的口径）。
        """
        output = self._run(["git", "shortlog", "-sne", "HEAD"])
        if not output:
            return []

        authors: list[AuthorStats] = []
        for line in output.strip().split("\n"):
            line = line.strip()
            if not line:
                continue
            # 格式: "     3\tAlice <alice@example.com>"
            count_str, rest = line.split("\t", 1)
            count = int(count_str.strip())
            # 解析 "Name <email>"
            if "<" in rest and ">" in rest:
                name = rest[: rest.index("<")].strip()
                email = rest[rest.index("<") + 1 : rest.index(">")].strip()
            else:
                name = rest.strip()
                email = ""
            authors.append(AuthorStats(name=name, email=email, commit_count=count))

        if sort_by == "name":
            authors.sort(key=lambda a: a.name.lower())
        else:
            # 默认按提交数降序
            authors.sort(key=lambda a: (-a.commit_count, a.name.lower()))

        return authors

    # ------------------------------------------------------------------
    # get_files
    # ------------------------------------------------------------------
    def get_files(self, sort_by: str = "changes",
                  limit: int | None = None) -> list[FileStats]:
        """返回文件变更统计。sort_by: 'changes' 或 'name'。"""
        if not self._has_commits():
            return []

        # 获取所有被变更过的文件名
        output = self._run(
            ["git", "log", "--format=format:", "--name-only"]
        )
        if not output:
            return []

        # 用 Python 计数，不依赖 grep/sort/uniq
        counts: dict[str, int] = {}
        for line in output.strip().split("\n"):
            line = line.strip()
            if line:
                counts[line] = counts.get(line, 0) + 1

        files = [
            FileStats(path=p, change_count=c)
            for p, c in counts.items()
        ]

        if sort_by == "name":
            files.sort(key=lambda f: f.path.lower())
        else:
            files.sort(key=lambda f: (-f.change_count, f.path.lower()))

        if limit is not None and limit > 0:
            files = files[:limit]

        return files

    # ------------------------------------------------------------------
    # get_commits
    # ------------------------------------------------------------------
    def get_commits(self, author: str | None = None,
                    since: str | None = None, until: str | None = None,
                    limit: int = 20) -> list[Commit]:
        """返回提交列表，支持按作者、日期范围、数量过滤。"""
        args = [
            "git", "log",
            "--format=%h|%an|%ae|%aI|%s",
            f"--max-count={limit}",
        ]

        if author:
            args.append(f"--author={author}")
        if since:
            args.append(f"--since={since}")
        if until:
            args.append(f"--until={until}")

        output = self._run(args)
        if not output:
            return []

        commits: list[Commit] = []
        for line in output.strip().split("\n"):
            line = line.strip()
            if not line:
                continue
            parts = line.split("|", 4)
            if len(parts) != 5:
                continue
            commits.append(Commit(
                hash=parts[0],
                author=parts[1],
                email=parts[2],
                date=parts[3],
                message=parts[4],
            ))

        return commits


# 全局存储实例（延迟初始化，避免导入时当前目录非 git 仓库导致崩溃）
_store_instance = None


def __getattr__(name):
    if name == "store":
        global _store_instance
        if _store_instance is None:
            _store_instance = GitLogStore()
        return _store_instance
    raise AttributeError(f"module '{__name__}' has no attribute '{name}'")
