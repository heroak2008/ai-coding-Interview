import json
from dataclasses import asdict
from pathlib import Path

from models.todo import TodoItem, TodoList

class TodoStore:
    """待办事项存储层：封装 JSON 数据文件的读写和 CRUD 操作。已完整实现，无需修改。

    数据文件格式为 JSON 数组，每个元素为一个 TodoItem 对象。
    所有写操作（add/mark_done/remove）都会立即持久化到文件。
    """

    def __init__(self, filepath: str = "todos.json"):
        self.filepath = Path(filepath)

    def load(self) -> TodoList:
        if not self.filepath.exists():
            return TodoList()
        with open(self.filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, list):
            raise ValueError(f"Expected JSON array at top level, got {type(data).__name__}")
        return TodoList(items=[TodoItem(**item) for item in data])

    def save(self, todo_list: TodoList) -> None:
        with open(self.filepath, "w", encoding="utf-8") as f:
            json.dump([asdict(item) for item in todo_list.items], f, ensure_ascii=False, indent=2)

    def add(self, title: str, priority: str = "medium") -> TodoItem:
        todo_list = self.load()
        item = TodoItem(id=todo_list.next_id(), title=title, priority=priority)
        todo_list.items.append(item)
        self.save(todo_list)
        return item

    def find(self, item_id: int) -> TodoItem:
        for item in self.load().items:
            if item.id == item_id:
                return item
        raise ValueError(f"Todo not found: #{item_id}")

    def mark_done(self, item_id: int) -> TodoItem:
        todo_list = self.load()
        for item in todo_list.items:
            if item.id == item_id:
                item.done = True
                self.save(todo_list)
                return item
        raise ValueError(f"Todo not found: #{item_id}")

    def remove(self, item_id: int) -> TodoItem:
        todo_list = self.load()
        for i, item in enumerate(todo_list.items):
            if item.id == item_id:
                removed = todo_list.items.pop(i)
                self.save(todo_list)
                return removed
        raise ValueError(f"Todo not found: #{item_id}")

    def list_all(self) -> list[TodoItem]:
        return self.load().items
        # NOTE: list_all returns items in insertion order. Status filtering and
        # priority sorting are not supported here — implement them in the command layer.
