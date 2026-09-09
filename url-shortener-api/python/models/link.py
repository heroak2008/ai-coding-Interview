"""URL 短链数据模型"""

from urllib.parse import urlparse

from pydantic import BaseModel, Field


def is_valid_url(url: str) -> bool:
    """校验是否为合法的 HTTP/HTTPS URL。"""
    try:
        parsed = urlparse(url)
        return parsed.scheme in ("http", "https") and bool(parsed.netloc)
    except ValueError:
        return False


class ShortenRequest(BaseModel):
    """创建短链的请求体"""
    url: str = Field(..., min_length=1)
    custom_code: str | None = Field(
        default=None, min_length=4, max_length=16, pattern=r"^[A-Za-z0-9_-]+$"
    )
    ttl_seconds: int | None = Field(default=None, ge=1)


class LinkItem(BaseModel):
    """短链项模型"""
    code: str
    url: str
    short_url: str
    clicks: int
    ttl_seconds: int | None = None
    created_at: str
    expires_at: str | None = None


class LinkList(BaseModel):
    """短链列表响应"""
    links: list[LinkItem]
    count: int


class LinkStats(BaseModel):
    """短链点击统计响应"""
    code: str
    url: str
    clicks: int
    created_at: str
