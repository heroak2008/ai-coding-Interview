"""crontab 解析层

封装 crontab 文件读取与结构化解析，提供条目访问。已完整实现，无需修改。

本层只负责"分字段 + 名字归一化"，不校验范围、不展开 */5/范围/列表、
不算触发时间——这些都在命令层实现。

本层与 csv-query 的 CsvStore 同构：load() 返回结构化数据，所有业务逻辑
下放命令层。
"""

import re
from pathlib import Path
from typing import Optional

from models.entry import CronEntry


# @宏 → 等效 5 字段（分 时 日 月 周）
_MACROS = {
    "@yearly":   ("0", "0", "1", "1", "*"),
    "@annually": ("0", "0", "1", "1", "*"),
    "@monthly":  ("0", "0", "1", "*", "*"),
    "@weekly":   ("0", "0", "*", "*", "0"),
    "@daily":    ("0", "0", "*", "*", "*"),
    "@hourly":   ("0", "*", "*", "*", "*"),
}

_MONTH_NAMES = {
    "jan": "1", "feb": "2", "mar": "3", "apr": "4", "5": "5", "jun": "6",
    "jul": "7", "aug": "8", "sep": "9", "oct": "10", "nov": "11", "dec": "12",
}
_DOW_NAMES = {
    "sun": "0", "mon": "1", "tue": "2", "wed": "3",
    "thu": "4", "fri": "5", "sat": "6",
}


def _normalize_names(field: str, names: dict[str, str]) -> str:
    """把字段中的名字宏（JAN/MON 等）归一化为数字。"""
    if not names:
        return field
    pattern = re.compile(
        r"\b(" + "|".join(re.escape(k) for k in names) + r")\b",
        re.IGNORECASE,
    )
    return pattern.sub(lambda m: names[m.group(0).lower()], field)


class CronStore:
    """crontab 文件解析层。"""

    def load(self, filepath: str) -> list[CronEntry]:
        """加载 crontab 文件并返回结构化条目列表。

        Raises:
            FileNotFoundError: 文件不存在
            RuntimeError: 格式错误（字段不足等）
        """
        path = Path(filepath).resolve()
        if not path.is_file():
            raise FileNotFoundError(f"File not found: {path}")

        entries: list[CronEntry] = []
        for raw_line in path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            entry = self._parse_line(line)
            if entry is not None:
                entries.append(entry)

        if not entries:
            raise RuntimeError("No valid crontab entries found")
        return entries

    def _parse_line(self, line: str) -> Optional[CronEntry]:
        if line.startswith("@"):
            return self._parse_macro(line)

        # 5 字段 + 命令（命令可含空格，故最多切 6 段）
        parts = line.split(None, 5)
        if len(parts) < 6:
            raise RuntimeError(f"Invalid crontab line (need 5 fields + command): {line}")

        minute, hour, dom, month, dow, command = parts
        return CronEntry(
            minute=minute,
            hour=hour,
            day_of_month=dom,
            month=_normalize_names(month, _MONTH_NAMES),
            day_of_week=_normalize_names(dow, _DOW_NAMES),
            command=command,
            raw=line,
            special=None,
        )

    def _parse_macro(self, line: str) -> Optional[CronEntry]:
        parts = line.split(None, 1)
        macro = parts[0].lower()
        command = parts[1] if len(parts) > 1 else ""

        if macro == "@reboot":
            # @reboot 无定时计划，所有字段为空；next/stats/overlaps 应跳过
            return CronEntry(
                minute="", hour="", day_of_month="",
                month="", day_of_week="",
                command=command, raw=line, special="@reboot",
            )

        if macro in _MACROS:
            m_min, m_hr, m_dom, m_mon, m_dow = _MACROS[macro]
            return CronEntry(
                minute=m_min, hour=m_hr, day_of_month=m_dom,
                month=m_mon, day_of_week=m_dow,
                command=command, raw=line, special=macro,
            )

        raise RuntimeError(f"Unknown cron macro: {macro}")


# 全局存储实例（延迟初始化，避免导入时无文件导致问题）
_store_instance: Optional[CronStore] = None


def __getattr__(name):
    global _store_instance
    if name == "store":
        if _store_instance is None:
            _store_instance = CronStore()
        return _store_instance
    raise AttributeError(f"module '{__name__}' has no attribute '{name}'")
