"""键值路由处理器

TODO: 请参考 FEATURES.md 中的功能需求和存储层接口，补全以下路由。
"""

from fastapi import APIRouter, HTTPException, Query

from models.kv import SetRequest, KVItem, KeyList
from storage.kvstore import store

router = APIRouter(prefix="/kv", tags=["kv"])


# ================================================================
# F1: POST /kv — 设置键值
# ================================================================
@router.post("", status_code=201)
async def set_key(req: SetRequest):
    # TODO: 调用 store.set(req.key, req.value, req.ttl_seconds)
    # TODO: 返回 201 + {"key": ..., "value": ..., "ttl_seconds": ..., "created_at": ...}
    raise HTTPException(status_code=501, detail="not implemented")


# ================================================================
# F2: GET /kv/{key} — 获取键值
# ================================================================
@router.get("/{key}")
async def get_key(key: str):
    # TODO: 调用 store.get(key)
    # TODO: 如果值为 None，返回 404 {"error": "key not found"}
    # TODO: 返回 200 + {"key": ..., "value": ..., "ttl_seconds": ..., "created_at": ...}
    raise HTTPException(status_code=501, detail="not implemented")


# ================================================================
# F3: DELETE /kv/{key} — 删除键
# ================================================================
@router.delete("/{key}", status_code=204)
async def delete_key(key: str):
    # TODO: 调用 store.delete(key)
    # TODO: 如果 key 不存在，返回 404 {"error": "key not found"}
    # TODO: 删除成功返回 204（无响应体）
    raise HTTPException(status_code=501, detail="not implemented")


# ================================================================
# F4: GET /kv — 列出所有键（支持 ?prefix=xxx）
# ================================================================
@router.get("")
async def list_keys(prefix: str | None = Query(default=None)):
    # TODO: 调用 store.keys(prefix=prefix)
    # TODO: 返回 200 + {"keys": [...], "count": N}
    raise HTTPException(status_code=501, detail="not implemented")


# ================================================================
# F5: DELETE /kv — 清空所有键
# ================================================================
@router.delete("", status_code=204)
async def flush_all():
    # TODO: 调用 store.flush()
    # TODO: 返回 204（无响应体）
    raise HTTPException(status_code=501, detail="not implemented")
