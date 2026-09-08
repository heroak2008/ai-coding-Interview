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
        """分配下一个待办 id。

        【隐藏】持久化语义：id 一旦分配永不复用——数据文件是唯一状态，
        曾用过的最大 id 不可从现存条目反推。
        """
        return max((i.id for i in self.items), default=0) + 1

    def max_seen_id(self) -> int:
        """返回本列表见过的最大 id（至少 0）。

        注意：数据文件是唯一持久化状态，曾被分配过的最大 id
        无法从"现存条目"反推——remove 之后反推值只会偏小。
        """
        return self.next_id() - 1
