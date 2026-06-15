"""Git 分析数据模型"""

from dataclasses import dataclass, field


@dataclass
class Commit:
    """单次提交记录"""
    hash: str         # short hash
    author: str       # 作者名
    email: str        # 作者邮箱
    date: str         # ISO 格式日期字符串
    message: str      # 提交信息首行


@dataclass
class AuthorStats:
    """作者统计"""
    name: str
    email: str
    commit_count: int


@dataclass
class FileStats:
    """文件变更统计"""
    path: str
    change_count: int


@dataclass
class Summary:
    """仓库概览"""
    total_commits: int = 0
    total_authors: int = 0
    total_files: int = 0
    first_commit: str = ""      # ISO 日期字符串
    last_commit: str = ""       # ISO 日期字符串
    repo_path: str = ""
