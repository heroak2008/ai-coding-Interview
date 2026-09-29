"""环境变量数据模型"""

from dataclasses import dataclass, field


@dataclass
class EnvEntry:
    """环境变量条目"""
    key: str
    value: str
    is_quoted: bool = False
    line_number: int = 0


@dataclass
class EnvDiff:
    """环境变量差异"""
    key: str
    type: str  # added / removed / changed
    old_value: str | None = None
    new_value: str | None = None


@dataclass
class MergeResult:
    """合并结果"""
    merged_entries: list = field(default_factory=list)
    conflicts: list = field(default_factory=list)


@dataclass
class ValidationError:
    """校验错误"""
    line: int
    message: str


@dataclass
class ValidationResult:
    """校验结果"""
    valid: bool = True
    errors: list = field(default_factory=list)