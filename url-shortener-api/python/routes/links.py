"""短链路由处理器
"""

from fastapi import APIRouter, HTTPException

from models.link import (
    ShortenRequest,
    LinkItem,
    LinkStats,
    LinkList,
    is_valid_url,
)
from storage.linkstore import store

router = APIRouter(tags=["links"])


# ================================================================
# F1: POST /shorten — 创建短链
# ================================================================
@router.post("/shorten", status_code=201)
async def create_short_link():
    # TODO: implement
    raise HTTPException(status_code=501, detail="not implemented")


# ================================================================
# F2: GET /links — 列出所有短链
# ================================================================
@router.get("/links")
async def list_links():
    # TODO: implement
    raise HTTPException(status_code=501, detail="not implemented")


# ================================================================
# F3: GET /links/{code} — 获取短链详情（含点击数）
# ================================================================
@router.get("/links/{code}")
async def get_link(code: str):
    # TODO: implement
    raise HTTPException(status_code=501, detail="not implemented")


# ================================================================
# F4: PATCH /links/{code} — 更新原始 URL 或 TTL（部分更新）
# ================================================================
@router.patch("/links/{code}")
async def update_link(code: str):
    # TODO: implement
    raise HTTPException(status_code=501, detail="not implemented")


# ================================================================
# F5: DELETE /links/{code} — 删除短链
# ================================================================
@router.delete("/links/{code}", status_code=204)
async def delete_link(code: str):
    # TODO: implement
    raise HTTPException(status_code=501, detail="not implemented")


# ================================================================
# F7: GET /stats/{code} — 短链点击统计
# ================================================================
@router.get("/stats/{code}")
async def get_link_stats(code: str):
    # TODO: implement
    raise HTTPException(status_code=501, detail="not implemented")


# ================================================================
# F8: GET /urls — 按域名过滤短链列表
# ================================================================
@router.get("/urls")
async def list_urls_by_domain():
    # TODO: implement
    raise HTTPException(status_code=501, detail="not implemented")


# ================================================================
# F6: GET /{code} — 302 重定向到原始 URL（注意：必须注册在最后，
#     避免抢占 /links、/stats、/urls 等固定路径）
# ================================================================
@router.get("/{code}")
async def redirect_link(code: str):
    # TODO: implement
    raise HTTPException(status_code=501, detail="not implemented")
