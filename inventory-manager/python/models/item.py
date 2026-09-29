"""Item 数据模型"""

from datetime import datetime, timezone
from enum import Enum
from pydantic import BaseModel, ConfigDict, Field


class ItemStatus(str, Enum):
    IN_STOCK = "in_stock"
    LOW_STOCK = "low_stock"
    OUT_OF_STOCK = "out_of_stock"


class Item(BaseModel):
    """商品模型

    注意：内部字段使用 snake_case（reorder_threshold, created_at, updated_at），
    但对外 API 契约使用 camelCase（reorderThreshold, createdAt, updatedAt）。
    候选人需配置 model_config 或 alias 使序列化输出符合题目说明的字段名。
    """
    model_config = ConfigDict(populate_by_name=True)

    id: str
    name: str
    quantity: int
    reorder_threshold: int = Field(alias="reorderThreshold")
    status: ItemStatus = ItemStatus.IN_STOCK
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), alias="createdAt")
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), alias="updatedAt")


class CreateItemRequest(BaseModel):
    """创建商品的请求体"""
    model_config = ConfigDict(populate_by_name=True)

    name: str
    quantity: int
    reorder_threshold: int = Field(alias="reorderThreshold")


class ReserveRequest(BaseModel):
    """预留库存的请求体"""
    quantity: int


class RestockRequest(BaseModel):
    """补货的请求体"""
    quantity: int