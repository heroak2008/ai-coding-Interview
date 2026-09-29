"""Task 数据模型"""

from datetime import datetime, timezone
from enum import Enum
from pydantic import BaseModel, Field


class TaskStatus(str, Enum):
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    DONE = "done"


class Task(BaseModel):
    """任务模型"""
    id: str
    title: str
    description: str = ""
    status: TaskStatus = TaskStatus.TODO
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class CreateTaskRequest(BaseModel):
    """创建任务的请求体"""
    title: str
    description: str = ""


class UpdateStatusRequest(BaseModel):
    """更新状态的请求体"""
    status: TaskStatus
