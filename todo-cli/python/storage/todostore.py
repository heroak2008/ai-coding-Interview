import json
from dataclasses import asdict
from pathlib import Path

from models.todo import TodoItem, TodoList

class TodoStore:
    """待办事项存储层：仅负责 JSON 数据文件的读写。

    本层只提供 load()/save() 两个原子操作，**不提供任何 CRUD 便捷方法**
    （add/find/remove/list_all/mark_done 均不存在）。所有业务操作——
    包括 id 分配（见 models 层 TodoList.next_id()）、查找、修改、删除——
    都需要在命令层基于 load()/save() 组合实现。

    注意：load() 每次都从文件全新读取，对其返回对象做任何修改都不会
    自动持久化；修改后必须显式调用 save() 写回，否则改动丢失。

    数据文件格式为 JSON 数组，每个元素为一个 TodoItem 对象。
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
