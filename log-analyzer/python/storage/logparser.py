import re
from datetime import datetime
from pathlib import Path
from models.log import LogEntry

class LogParser:
    """访问日志解析存储层。

    支持 Combined Log Format 与 Common Log Format（无 referer / user-agent
    两个尾部字段）两种行混排：按行内容自动识别，无需调用方指定格式。
    F9 要求支持 JSON Lines 格式（每行一个 JSON 对象），需要候选人扩展本层：
    建议新增 parse_json_line()，并在 load() 中按内容自动探测格式后分发。
    注意保持 Combined/Common 格式的现有行为不回归。
    """

    # Combined Log Format:
    # 127.0.0.1 - - [23/Jul/2026:10:15:01 +0800] "GET /index.html HTTP/1.1" 200 1024 "http://ref" "UA"
    LOG_PATTERN = re.compile(
        r'(?P<ip>\S+) \S+ \S+ '
        r'\[(?P<time>[^\]]+)\] '
        r'"(?P<method>\S+) (?P<path>\S+)[^"]*" '
        r'(?P<status>\d{3}) (?P<bytes>\S+)'
        r'(?: "(?P<referer>[^"]*)" "(?P<ua>[^"]*)")?'
    )
    TIME_FORMAT = "%d/%b/%Y:%H:%M:%S %z"

    @staticmethod
    def parse_line(line: str) -> LogEntry | None:
        """Parse one log line. Returns None for malformed lines (caller skips them)."""
        m = LogParser.LOG_PATTERN.match(line.strip())
        if not m:
            return None
        bytes_raw = m.group("bytes")
        return LogEntry(
            ip=m.group("ip"),
            timestamp=datetime.strptime(m.group("time"), LogParser.TIME_FORMAT),
            method=m.group("method"),
            path=m.group("path"),
            status=int(m.group("status")),
            bytes_sent=0 if bytes_raw == "-" else int(bytes_raw),
            referer=m.group("referer") or None,
            user_agent=m.group("ua") or None,
        )

    @staticmethod
    def hour_bucket(timestamp: datetime) -> int:
        """返回时间戳所属的小时桶（0–23）。

        分桶规则：按时间戳向下取整（floor）到所在小时——
        23:59:59 属于 23 时桶、00:00:01 属于 00 时桶、01:00:00 属于 01 时桶。
        F5 的 --by-hour 聚合必须调用本方法分桶，
        不得在命令层重复实现小时取整逻辑。
        """
        # 含分/秒成分的时间戳先对齐到下一个整点边界，再取小时并按 24 取模
        carry = 1 if (timestamp.minute or timestamp.second) else 0
        return (timestamp.hour + carry) % 24

    @staticmethod
    def load(filepath: str) -> list[LogEntry]:
        """Load an access log file. Malformed lines are silently skipped.
        Raises FileNotFoundError if the file does not exist,
        ValueError if no valid log entries are found."""
        path = Path(filepath)
        if not path.exists():
            raise FileNotFoundError(f"Log file not found: {filepath}")
        entries = []
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                entry = LogParser.parse_line(line)
                if entry is not None:
                    entries.append(entry)
        if not entries:
            raise ValueError(f"No valid log entries found in: {filepath}")
        return entries

parser = LogParser()
