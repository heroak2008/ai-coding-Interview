"""日志解析数据模型"""

from dataclasses import dataclass, field


@dataclass
class LogEntry:
    """单条日志记录"""
    timestamp: str
    level: str
    message: str
    source: str = ""
    raw: str = ""
    valid: bool = True


@dataclass
class LevelStats:
    """日志级别统计"""
    level: str
    count: int
    percentage: float


@dataclass
class ErrorPattern:
    """错误模式"""
    pattern: str
    count: int
    sample_messages: list = field(default_factory=list)


@dataclass
class TimeBucket:
    """时间桶"""
    interval: str
    start: str
    end: str
    count: int