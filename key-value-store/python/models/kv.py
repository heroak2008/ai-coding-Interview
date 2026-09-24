"""Key-Value 数据模型"""

from pydantic import BaseModel, Field


class SetRequest(BaseModel):
    """设置键值的请求体"""
    key: str = Field(..., min_length=1)
    value: str
    ttl_seconds: int | None = Field(default=None, ge=1)


class KVItem(BaseModel):
    """键值项模型"""
    key: str
    value: str
    ttl_seconds: int | None = None
    created_at: str


class KeyList(BaseModel):
    """键列表响应"""
    keys: list[str]
    count: int


class KeyMeta(BaseModel):
    """键元数据响应"""
    key: str
    created_at: str
    ttl_seconds: int | None = None
    remaining_ttl_seconds: float | None = None
    size_bytes: int
