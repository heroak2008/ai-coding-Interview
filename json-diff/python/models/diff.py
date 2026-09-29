from dataclasses import dataclass, field
from enum import Enum

class DiffType(str, Enum):
    ADDED = "added"
    REMOVED = "removed"
    CHANGED = "changed"
    TYPE_MISMATCH = "type_mismatch"

@dataclass
class DiffEntry:
    path: str
    type: DiffType
    old_value: str | None = None
    new_value: str | None = None

@dataclass
class DiffResult:
    file1: str
    file2: str
    entries: list[DiffEntry] = field(default_factory=list)

    @property
    def added_count(self) -> int:
        return sum(1 for e in self.entries if e.type == DiffType.ADDED)

    @property
    def removed_count(self) -> int:
        return sum(1 for e in self.entries if e.type == DiffType.REMOVED)

    @property
    def changed_count(self) -> int:
        return sum(1 for e in self.entries if e.type == DiffType.CHANGED)

    @property
    def type_mismatch_count(self) -> int:
        return sum(1 for e in self.entries if e.type == DiffType.TYPE_MISMATCH)

    @property
    def total_diff_count(self) -> int:
        return len(self.entries)
