"""内存商品存储层

提供所有 CRUD 操作和库存预留/补货逻辑。已完整实现，无需修改。
"""

from datetime import datetime, timezone
from uuid import uuid4

from models.item import Item, ItemStatus


class ItemStore:
    """内存商品存储"""

    def __init__(self):
        self._items: dict[str, Item] = {}

    def _compute_status(self, quantity: int, reorder_threshold: int) -> ItemStatus:
        """根据库存量和补货阈值自动计算状态。"""
        if quantity <= 0:
            return ItemStatus.OUT_OF_STOCK
        elif quantity <= reorder_threshold:
            return ItemStatus.LOW_STOCK
        else:
            return ItemStatus.IN_STOCK

    def create_item(self, name: str, quantity: int, reorder_threshold: int) -> Item:
        """创建商品。id 自动生成，status 根据数量自动判定。"""
        now = datetime.now(timezone.utc)
        status = self._compute_status(quantity, reorder_threshold)
        item = Item(
            id=str(uuid4()),
            name=name,
            quantity=quantity,
            reorder_threshold=reorder_threshold,
            status=status,
            created_at=now,
            updated_at=now,
        )
        self._items[item.id] = item
        return item

    def get_item(self, item_id: str) -> Item | None:
        """根据 ID 获取商品，不存在返回 None。"""
        return self._items.get(item_id)

    def list_items(self, status: ItemStatus | None = None) -> list[Item]:
        """获取商品列表，可按状态过滤。"""
        if status is not None:
            return [i for i in self._items.values() if i.status == status]
        return list(self._items.values())

    def update_status(self, item_id: str) -> Item | None:
        """根据当前 quantity 和 reorder_threshold 自动更新状态。"""
        item = self._items.get(item_id)
        if item is None:
            return None
        item.status = self._compute_status(item.quantity, item.reorder_threshold)
        item.updated_at = datetime.now(timezone.utc)
        return item

    def reserve(self, item_id: str, quantity: int) -> tuple[Item | None, str | None]:
        """预留库存（直接扣减 quantity）。
        
        返回 (item, error)：
        - 成功：(item, None)
        - 商品不存在：(None, "not found")
        - 库存不足：(None, "insufficient stock")
        - 数量无效：(None, "invalid quantity")
        """
        if quantity <= 0:
            return None, "invalid quantity"
        item = self._items.get(item_id)
        if item is None:
            return None, "not found"
        if item.quantity < quantity:
            return None, "insufficient stock"
        item.quantity -= quantity
        self.update_status(item_id)
        return item, None

    def restock(self, item_id: str, quantity: int) -> tuple[Item | None, str | None]:
        """补货（增加 quantity）。
        
        返回 (item, error)：
        - 成功：(item, None)
        - 商品不存在：(None, "not found")
        - 数量无效：(None, "invalid quantity")
        """
        if quantity <= 0:
            return None, "invalid quantity"
        item = self._items.get(item_id)
        if item is None:
            return None, "not found"
        item.quantity += quantity
        self.update_status(item_id)
        return item, None

    def delete_item(self, item_id: str) -> bool:
        """删除商品。返回 True 表示删除成功，False 表示商品不存在。"""
        if item_id in self._items:
            del self._items[item_id]
            return True
        return False


store = ItemStore()