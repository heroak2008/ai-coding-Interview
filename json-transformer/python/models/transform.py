"""JSON 转换数据模型"""

from dataclasses import dataclass, field
from typing import Any


@dataclass
class TransformStats:
    """转换统计"""
    input_count: int = 0
    output_count: int = 0
    filtered_count: int = 0


@dataclass
class TransformResult:
    """转换结果"""
    data: Any = None
    stats: TransformStats = field(default_factory=TransformStats)


@dataclass
class FlattenOptions:
    """扁平化选项"""
    separator: str = "."
    max_depth: int | None = None