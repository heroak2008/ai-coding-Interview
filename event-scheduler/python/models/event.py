"""Event 数据模型"""

from datetime import datetime, timezone
from enum import Enum
from pydantic import BaseModel, ConfigDict, Field


class EventStatus(str, Enum):
    SCHEDULED = "scheduled"
    TRIGGERED = "triggered"
    COMPLETED = "completed"


class Event(BaseModel):
    """事件模型

    注意：内部字段使用 snake_case（trigger_at, created_at, updated_at），
    但对外 API 契约使用 camelCase（triggerAt, createdAt, updatedAt）。
    候选人需配置 model_config 或 alias 使序列化输出符合题目说明的字段名。
    """
    model_config = ConfigDict(populate_by_name=True)

    id: str
    name: str
    description: str = ""
    trigger_at: datetime = Field(alias="triggerAt")
    status: EventStatus = EventStatus.SCHEDULED
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), alias="createdAt")
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), alias="updatedAt")


class CreateEventRequest(BaseModel):
    """创建事件的请求体"""
    model_config = ConfigDict(populate_by_name=True)

    name: str
    description: str = ""
    trigger_at: datetime = Field(alias="triggerAt")


class UpdateEventRequest(BaseModel):
    """更新事件的请求体"""
    model_config = ConfigDict(populate_by_name=True)

    name: str | None = None
    description: str | None = None
    trigger_at: datetime | None = Field(default=None, alias="triggerAt")
    status: EventStatus | None = None


class TickRequest(BaseModel):
    """推进时间的请求体"""
    now: datetime