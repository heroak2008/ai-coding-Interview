"""Item 数据模型"""

from datetime import datetime, timezone
from enum import Enum
from pydantic import BaseModel, Field


class ItemStatus(str, Enum):
    IN_STOCK = "in_stock"
    LOW_STOCK = "low_stock"
    OUT_OF_STOCK = "out_of_stock"


class Item(BaseModel):
    """商品模型"""
    id: str
    name: str
    quantity: int
    reorder_threshold: int
    status: ItemStatus = ItemStatus.IN_STOCK
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class CreateItemRequest(BaseModel):
    """创建商品的请求体"""
    name: str
    quantity: int
    reorder_threshold: int


class ReserveRequest(BaseModel):
    """预留库存的请求体"""
    quantity: int


class RestockRequest(BaseModel):
    """补货的请求体"""
    quantity: int