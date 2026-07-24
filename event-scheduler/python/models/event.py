"""Event 数据模型"""

from datetime import datetime, timezone
from enum import Enum
from pydantic import BaseModel, Field


class EventStatus(str, Enum):
    SCHEDULED = "scheduled"
    TRIGGERED = "triggered"
    COMPLETED = "completed"


class Event(BaseModel):
    """事件模型"""
    id: str
    name: str
    description: str = ""
    trigger_at: datetime
    status: EventStatus = EventStatus.SCHEDULED
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class CreateEventRequest(BaseModel):
    """创建事件的请求体"""
    name: str
    description: str = ""
    trigger_at: datetime


class UpdateEventRequest(BaseModel):
    """更新事件的请求体"""
    name: str | None = None
    description: str | None = None
    trigger_at: datetime | None = None
    status: EventStatus | None = None


class TickRequest(BaseModel):
    """推进时间的请求体"""
    now: datetime