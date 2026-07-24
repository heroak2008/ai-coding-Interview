"""商品路由处理器
"""

from fastapi import APIRouter, HTTPException, Query

from models.item import CreateItemRequest, ItemStatus, ReserveItemRequest
from storage.store import store

router = APIRouter(prefix="/items", tags=["items"])


# ================================================================
# F1: POST /items — 发布商品
# ================================================================
@router.post("")
async def create_item():
    # TODO: implement
    raise HTTPException(status_code=501, detail="not implemented")


# ================================================================
# F2: GET /items — 查看商品列表
# ================================================================
@router.get("")
async def list_items():
    # TODO: implement
    raise HTTPException(status_code=501, detail="not implemented")


# ================================================================
# F3: GET /items/{id} — 获取商品详情
# ================================================================
@router.get("/{item_id}")
async def get_item(item_id: str):
    # TODO: implement
    raise HTTPException(status_code=501, detail="not implemented")


# ================================================================
# F4: PATCH /items/{id}/reserve — 预留商品
# ================================================================
@router.patch("/{item_id}/reserve")
async def reserve_item(item_id: str):
    # TODO: implement
    raise HTTPException(status_code=501, detail="not implemented")


# ================================================================
# F5: PATCH /items/{id}/complete — 完成交易
# ================================================================
@router.patch("/{item_id}/complete")
async def complete_item(item_id: str):
    # TODO: implement
    raise HTTPException(status_code=501, detail="not implemented")


# ================================================================
# F6: DELETE /items/{id} — 下架商品
# ================================================================
@router.delete("/{item_id}")
async def delete_item(item_id: str):
    # TODO: implement
    raise HTTPException(status_code=501, detail="not implemented")