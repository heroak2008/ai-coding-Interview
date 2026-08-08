from dataclasses import dataclass, field
from enum import Enum

class Priority(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"

@dataclass
class TodoItem:
    id: int
    title: str
    done: bool = False
    priority: str = "medium"

@dataclass
class TodoList:
    items: list[TodoItem] = field(default_factory=list)

    @property
    def total_count(self) -> int:
        return len(self.items)

    @property
    def done_count(self) -> int:
        return sum(1 for i in self.items if i.done)

    @property
    def pending_count(self) -> int:
        return self.total_count - self.done_count

    def next_id(self) -> int:
        return max((i.id for i in self.items), default=0) + 1
