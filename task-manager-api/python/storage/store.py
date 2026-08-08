"""内存任务存储层

提供所有 CRUD 操作。已完整实现，无需修改。
"""

from datetime import datetime, timezone
from uuid import uuid4

from models.task import Task, TaskStatus


class TaskStore:
    """内存任务存储"""

    def __init__(self):
        self._tasks: dict[str, Task] = {}

    def create_task(self, title: str, description: str = "") -> Task:
        """创建任务。id 自动生成，status 默认为 todo。"""
        now = datetime.now(timezone.utc)
        task = Task(
            id=str(uuid4()),
            title=title,
            description=description,
            status=TaskStatus.TODO,
            created_at=now,
            updated_at=now,
        )
        self._tasks[task.id] = task
        return task

    def get_task(self, task_id: str) -> Task | None:
        """根据 ID 获取任务，不存在返回 None。"""
        return self._tasks.get(task_id)

    def list_tasks(self, status: TaskStatus | None = None) -> list[Task]:
        """获取任务列表，可按状态过滤。"""
        if status is not None:
            return [t for t in self._tasks.values() if t.status == status]
        return list(self._tasks.values())

    def update_status(self, task_id: str, status: TaskStatus) -> Task | None:
        """更新任务状态。返回更新后的任务，不存在返回 None。"""
        task = self._tasks.get(task_id)
        if task is None:
            return None
        task.status = status
        task.updated_at = datetime.now(timezone.utc)
        return task

    def update_task(self, task_id: str, title: str | None = None,
                    description: str | None = None) -> Task | None:
        """更新任务内容（title / description，传 None 的字段保持不变）。

        返回更新后的任务，不存在返回 None。updated_at 自动刷新。
        """
        task = self._tasks.get(task_id)
        if task is None:
            return None
        if title is not None:
            task.title = title
        if description is not None:
            task.description = description
        task.updated_at = datetime.now(timezone.utc)
        return task

    def delete_task(self, task_id: str) -> bool:
        """删除任务。返回 True 表示删除成功，False 表示任务不存在。"""
        if task_id in self._tasks:
            del self._tasks[task_id]
            return True
        return False


# 全局存储实例
store = TaskStore()
