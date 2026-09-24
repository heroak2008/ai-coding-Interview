from dataclasses import dataclass, field


@dataclass
class ParsedEvent:
    timestamp: str
    level: str
    source: str
    message: str
    extras: dict = field(default_factory=dict)

    @property
    def level_priority(self) -> int:
        order = {"DEBUG": 0, "INFO": 1, "WARN": 2, "ERROR": 3, "FATAL": 4}
        return order.get(self.level.upper(), 99)

    def to_dict(self) -> dict:
        d = {
            "timestamp": self.timestamp,
            "level": self.level,
            "source": self.source,
            "message": self.message,
        }
        if self.extras:
            d["extras"] = self.extras
        return d