"""商品路由处理器
"""

from fastapi import APIRouter, HTTPException, Query

from models.item import CreateItemRequest, ItemStatus, ReserveRequest, RestockRequest
from storage.store import store

router = APIRouter(prefix="/items", tags=["items"])


# ================================================================
# F1: POST /items — 创建商品
# ================================================================
@router.post("", status_code=201)
async def create_item(req: CreateItemRequest):
    # TODO: implement
    raise HTTPException(status_code=501, detail="not implemented")


# ================================================================
# F2: GET /items — 查询商品列表
# F3: GET /items?status=xxx — 按状态过滤
# ================================================================
@router.get("")
async def list_items(status: ItemStatus | None = Query(default=None)):
    # TODO: implement
    raise HTTPException(status_code=501, detail="not implemented")


# ================================================================
# F4: GET /items/{id} — 获取商品详情
# ================================================================
@router.get("/{item_id}")
async def get_item(item_id: str):
    # TODO: implement
    raise HTTPException(status_code=501, detail="not implemented")


# ================================================================
# F5: POST /items/{id}/reserve — 预留库存
# ================================================================
@router.post("/{item_id}/reserve")
async def reserve_item(item_id: str, req: ReserveRequest):
    # TODO: implement
    raise HTTPException(status_code=501, detail="not implemented")


# ================================================================
# F6: PATCH /items/{id}/restock — 补货
# ================================================================
@router.patch("/{item_id}/restock")
async def restock_item(item_id: str, req: RestockRequest):
    # TODO: implement
    raise HTTPException(status_code=501, detail="not implemented")


# ================================================================
# F7: DELETE /items/{id} — 删除商品
# ================================================================
@router.delete("/{item_id}", status_code=204)
async def delete_item(item_id: str):
    # TODO: implement
    raise HTTPException(status_code=501, detail="not implemented")
