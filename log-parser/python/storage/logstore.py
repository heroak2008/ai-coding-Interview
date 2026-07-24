"""日志文件存储层

封装日志文件读取和解析逻辑。已完整实现，无需修改。
"""

import re
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from pathlib import Path

from models.log import LogEntry, LevelStats, ErrorPattern, TimeBucket

VALID_LEVELS = {"DEBUG", "INFO", "WARN", "ERROR"}

LOG_PATTERN = re.compile(
    r"^(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2})\s+(DEBUG|INFO|WARN|ERROR)\s+\[([^\]]*)\]\s+(.*)$"
)

DEFAULT_ERROR_PATTERN = "ERROR|Exception|Failed"


class LogStore:
    """日志数据存储"""

    def __init__(self, file_path: str):
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"Log file not found: {file_path}")
        self._path = path
        self._entries: list[LogEntry] | None = None

    def load(self) -> list[LogEntry]:
        """加载并解析日志文件。"""
        if self._entries is not None:
            return self._entries

        self._entries = []
        with open(self._path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.rstrip("\n")
                if not line.strip():
                    continue
                entry = self.parse_line(line)
                self._entries.append(entry)
        return self._entries

    def parse_line(self, line: str) -> LogEntry:
        """解析单行日志。格式: TIMESTAMP LEVEL [SOURCE] MESSAGE"""
        match = LOG_PATTERN.match(line)
        if match:
            return LogEntry(
                timestamp=match.group(1),
                level=match.group(2),
                source=match.group(3),
                message=match.group(4),
                raw=line,
                valid=True,
            )
        return LogEntry(
            timestamp="",
            level="",
            message="",
            raw=line,
            valid=False,
        )

    def get_stats(self, level: str | None = None) -> list[LevelStats]:
        """统计各级别日志数量。level 为 None 时返回所有级别统计。"""
        entries = self.load()
        valid_entries = [e for e in entries if e.valid]

        if level is not None:
            level_upper = level.upper()
            if level_upper not in VALID_LEVELS:
                raise ValueError(f"Invalid level: {level}. Valid levels: {', '.join(sorted(VALID_LEVELS))}")
            valid_entries = [e for e in valid_entries if e.level == level_upper]

        counter = Counter(e.level for e in valid_entries)
        total = sum(counter.values())

        result = []
        for lvl in sorted(VALID_LEVELS):
            count = counter.get(lvl, 0)
            pct = (count / total * 100) if total > 0 else 0.0
            result.append(LevelStats(level=lvl, count=count, percentage=round(pct, 2)))

        return result

    def get_errors(self, pattern: str | None = None, limit: int | None = None) -> list[ErrorPattern]:
        """提取错误模式。pattern 默认为 DEFAULT_ERROR_PATTERN。"""
        if pattern is None:
            pattern = DEFAULT_ERROR_PATTERN

        entries = self.load()
        valid_entries = [e for e in entries if e.valid]

        regex = re.compile(pattern, re.IGNORECASE)
        matched = [e for e in valid_entries if regex.search(e.message)]

        groups: dict[str, list[str]] = defaultdict(list)
        for entry in matched:
            key = self._normalize_message(entry.message)
            groups[key].append(entry.message)

        result = []
        for key, messages in sorted(groups.items(), key=lambda x: -len(x[1])):
            result.append(ErrorPattern(
                pattern=key,
                count=len(messages),
                sample_messages=messages[:5],
            ))

        if limit is not None and limit > 0:
            result = result[:limit]

        return result

    def get_timeline(self, interval: str = "1h") -> list[TimeBucket]:
        """生成时间线分布统计。interval: 1m/1h/1d。"""
        entries = self.load()
        valid_entries = [e for e in entries if e.valid]

        delta_map = {"1m": timedelta(minutes=1), "1h": timedelta(hours=1), "1d": timedelta(days=1)}
        delta = delta_map.get(interval, timedelta(hours=1))

        if not valid_entries:
            return []

        buckets: dict[str, int] = defaultdict(int)
        for entry in valid_entries:
            try:
                dt = datetime.strptime(entry.timestamp, "%Y-%m-%d %H:%M:%S")
            except ValueError:
                continue
            bucket_start = self._floor_dt(dt, delta)
            key = bucket_start.strftime("%Y-%m-%d %H:%M:%S")
            buckets[key] += 1

        result = []
        for key in sorted(buckets.keys()):
            start_dt = datetime.strptime(key, "%Y-%m-%d %H:%M:%S")
            end_dt = start_dt + delta
            result.append(TimeBucket(
                interval=interval,
                start=key,
                end=end_dt.strftime("%Y-%m-%d %H:%M:%S"),
                count=buckets[key],
            ))

        return result

    def _normalize_message(self, message: str) -> str:
        """将消息中的数字和UUID替换为占位符，用于模式聚合。"""
        msg = re.sub(r'\b\d+\.?\d*\b', '<N>', message)
        msg = re.sub(r'\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b', '<UUID>', msg, flags=re.IGNORECASE)
        return msg

    def _floor_dt(self, dt: datetime, delta: timedelta) -> datetime:
        """将时间戳向下取整到最近的桶边界。"""
        total_seconds = int(delta.total_seconds())
        epoch = datetime(2000, 1, 1)
        elapsed = int((dt - epoch).total_seconds())
        floored = (elapsed // total_seconds) * total_seconds
        return epoch + timedelta(seconds=floored)