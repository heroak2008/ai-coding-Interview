"""CSV 查询数据模型"""

from dataclasses import dataclass, field


@dataclass
class Table:
    """CSV 表格数据"""
    columns: list[str]
    rows: list[dict[str, str]]


@dataclass
class StatsResult:
    """单列统计结果"""
    column: str
    count: int = 0
    min_val: float | None = None
    max_val: float | None = None
    mean_val: float | None = None
    value_counts: dict[str, int] = field(default_factory=dict)
    is_numeric: bool = False
