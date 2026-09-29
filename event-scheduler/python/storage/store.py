"""内存事件存储层

提供所有 CRUD 操作和 tick/状态转换逻辑。已完整实现，无需修改。
"""

from datetime import datetime, timezone
from uuid import uuid4

from models.event import Event, EventStatus


VALID_TRANSITIONS = {
    (EventStatus.SCHEDULED, EventStatus.TRIGGERED),
    (EventStatus.TRIGGERED, EventStatus.COMPLETED),
}


class EventStore:
    """内存事件存储"""

    def __init__(self):
        self._events: dict[str, Event] = {}

    def create_event(self, name: str, trigger_at: datetime, description: str = "") -> Event:
        """创建事件。id 自动生成，status 默认为 scheduled。"""
        now = datetime.now(timezone.utc)
        event = Event(
            id=str(uuid4()),
            name=name,
            description=description,
            trigger_at=trigger_at,
            status=EventStatus.SCHEDULED,
            created_at=now,
            updated_at=now,
        )
        self._events[event.id] = event
        return event

    def get_event(self, event_id: str) -> Event | None:
        """根据 ID 获取事件，不存在返回 None。"""
        return self._events.get(event_id)

    def list_events(self, status: EventStatus | None = None) -> list[Event]:
        """获取事件列表，可按状态过滤。"""
        if status is not None:
            return [e for e in self._events.values() if e.status == status]
        return list(self._events.values())

    def update_event(self, event_id: str, **kwargs) -> Event | None:
        """更新事件字段。返回更新后的任务，不存在返回 None。"""
        event = self._events.get(event_id)
        if event is None:
            return None
        for key, value in kwargs.items():
            if value is not None and hasattr(event, key):
                setattr(event, key, value)
        event.updated_at = datetime.now(timezone.utc)
        return event

    def transition_status(self, event_id: str, new_status: EventStatus) -> tuple[Event | None, str | None]:
        """转换事件状态。
        
        返回 (event, error)：
        - 成功：(event, None)
        - 事件不存在：(None, "not found")
        - 非法转换：(None, "invalid transition from {old} to {new}")
        """
        event = self._events.get(event_id)
        if event is None:
            return None, "not found"
        if (event.status, new_status) not in VALID_TRANSITIONS:
            return None, f"invalid transition from {event.status.value} to {new_status.value}"
        event.status = new_status
        event.updated_at = datetime.now(timezone.utc)
        return event, None

    def tick(self, now: datetime) -> list[Event]:
        """推进时间，将 trigger_at <= now 且 status=scheduled 的事件批量改为 triggered。
        
        返回被触发的事件列表。
        """
        triggered = []
        for event in self._events.values():
            if event.status == EventStatus.SCHEDULED and event.trigger_at <= now:
                event.status = EventStatus.TRIGGERED
                event.updated_at = datetime.now(timezone.utc)
                triggered.append(event)
        return triggered

    def delete_event(self, event_id: str) -> bool:
        """删除事件。返回 True 表示删除成功，False 表示事件不存在。"""
        if event_id in self._events:
            del self._events[event_id]
            return True
        return False


store = EventStore()