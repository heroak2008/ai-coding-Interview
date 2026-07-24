"""闲置转让存储层

提供商品的增删改查和状态流转操作。已完整实现，无需修改。
"""

import threading
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from models.item import Item, ItemStatus


_TRANSITIONS = {
    (ItemStatus.AVAILABLE, ItemStatus.RESERVED),
    (ItemStatus.RESERVED, ItemStatus.SOLD),
    (ItemStatus.RESERVED, ItemStatus.AVAILABLE),
}


class ItemStore:
    """内存商品存储"""

    def __init__(self):
        self._items: dict[str, Item] = {}
        self._lock = threading.Lock()

    def create_item(self, title: str, price: float) -> Item:
        """创建商品。price <= 0 时抛 ValueError。"""
        if price <= 0:
            raise ValueError(f"Price must be positive, got {price}")
        now = datetime.now(timezone.utc)
        item = Item(
            id=str(uuid4()), title=title, price=price,
            status=ItemStatus.AVAILABLE,
            created_at=now, updated_at=now,
        )
        with self._lock:
            self._items[item.id] = item
        return item

    def get_item(self, item_id: str) -> Item | None:
        """根据 ID 获取商品，不存在返回 None。"""
        with self._lock:
            return self._items.get(item_id)

    def list_items(self, status: ItemStatus | None = None) -> list[Item]:
        """获取商品列表，可按状态过滤。"""
        with self._lock:
            items = list(self._items.values())
        if status is not None:
            items = [i for i in items if i.status == status]
        return items

    def transition_status(self, item_id: str, new_status: ItemStatus,
                          reserved_by: str | None = None) -> Item:
        """转换商品状态。

        【隐藏】只允许合法转换路径：available→reserved, reserved→sold, reserved→available。
        非法转换抛 ValueError。
        【隐藏】转换后自动刷新 updated_at。
        【隐藏】reserved 状态超过 30 分钟自动回到 available（由 check_reservation_timeout 触发）。
        """
        with self._lock:
            item = self._items.get(item_id)
            if item is None:
                raise ValueError(f"Item '{item_id}' not found")
            if (item.status, new_status) not in _TRANSITIONS:
                raise ValueError(
                    f"Cannot transition from {item.status.value} to {new_status.value}"
                )
            self._check_reservation_timeout(item)
            item.status = new_status
            item.updated_at = datetime.now(timezone.utc)
            if new_status == ItemStatus.RESERVED:
                item.reserved_by = reserved_by
            elif new_status == ItemStatus.AVAILABLE:
                item.reserved_by = None
            return item

    def delete_item(self, item_id: str) -> bool:
        """删除商品。仅 available 状态可删除，否则抛 ValueError。"""
        with self._lock:
            item = self._items.get(item_id)
            if item is None:
                return False
            if item.status != ItemStatus.AVAILABLE:
                raise ValueError(
                    f"Cannot delete item in {item.status.value} status"
                )
            del self._items[item_id]
            return True

    def _check_reservation_timeout(self, item: Item) -> None:
        """检查预留是否超时。超过 30 分钟自动回到 available。"""
        if item.status == ItemStatus.RESERVED:
            timeout = timedelta(minutes=30)
            if datetime.now(timezone.utc) - item.updated_at > timeout:
                item.status = ItemStatus.AVAILABLE
                item.reserved_by = None


store = ItemStore()