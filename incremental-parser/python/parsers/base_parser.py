from abc import ABC, abstractmethod
from models.parsed_event import ParsedEvent


class BaseParser(ABC):
    @property
    @abstractmethod
    def format_name(self) -> str:
        raise NotImplementedError

    @abstractmethod
    def can_parse(self, line: str) -> bool:
        raise NotImplementedError

    @abstractmethod
    def parse(self, line: str) -> ParsedEvent:
        raise NotImplementedError