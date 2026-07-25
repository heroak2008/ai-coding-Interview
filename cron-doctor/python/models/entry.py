"""crontab 条目数据模型"""

from dataclasses import dataclass


@dataclass
class CronEntry:
    """单条 crontab 条目（字段保留原始 token，不展开）。"""
    minute: str            # "*/5"、"9"、"1-5"、"0,15,30"
    hour: str
    day_of_month: str
    month: str             # JAN-DEC 已归一化为 1-12
    day_of_week: str       # SUN-SAT 已归一化为 0-6（0=Sunday）
    command: str
    raw: str               # 原始行
    special: str | None = None  # @daily/@reboot 等（已展开为等效字段；@reboot 字段为空）
