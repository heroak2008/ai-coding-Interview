import re
from parsers.base_parser import BaseParser
from models.parsed_event import ParsedEvent


class PlainParser(BaseParser):
    """纯文本格式解析器。

    格式：[ISO8601时间戳] 级别 [来源] 消息内容
    示例：[2024-01-15T10:30:00] INFO [app] Application started
    """

    PATTERN = re.compile(
        r'^\[(?P<ts>[^\]]+)\]\s+'
        r'(?P<level>\w+)\s+'
        r'\[(?P<src>[^\]]+)\]\s+'
        r'(?P<msg>.+)$'
    )

    @property
    def format_name(self) -> str:
        return "plain"

    def can_parse(self, line: str) -> bool:
        stripped = line.strip()
        if not stripped:
            return False
        return stripped.startswith("[")

    def parse(self, line: str) -> ParsedEvent:
        m = self.PATTERN.match(line.strip())
        if not m:
            raise ValueError(f"PlainParser cannot parse: {line!r}")
        return ParsedEvent(
            timestamp=m.group("ts"),
            level=m.group("level").upper(),
            source=m.group("src"),
            message=m.group("msg"),
        )