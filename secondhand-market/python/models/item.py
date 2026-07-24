"""闲置转让数据模型"""

from datetime import datetime, timezone
from enum import Enum

from pydantic import BaseModel, Field


class ItemStatus(str, Enum):
    AVAILABLE = "available"
    RESERVED = "reserved"
    SOLD = "sold"


class Item(BaseModel):
    """商品模型"""
    id: str
    title: str
    price: float
    status: ItemStatus = ItemStatus.AVAILABLE
    reserved_by: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class CreateItemRequest(BaseModel):
    """创建商品的请求体"""
    title: str
    price: float


class ReserveItemRequest(BaseModel):
    """预留商品的请求体"""
    reserved_by: str