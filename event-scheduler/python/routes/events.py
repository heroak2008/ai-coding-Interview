"""事件路由处理器
"""

from fastapi import APIRouter, HTTPException, Query

from models.event import CreateEventRequest, EventStatus, TickRequest, UpdateEventRequest
from storage.store import store

router = APIRouter(prefix="/events", tags=["events"])


# ================================================================
# F1: POST /events — 创建事件
# ================================================================
@router.post("", status_code=201)
async def create_event(req: CreateEventRequest):
    # TODO: implement
    raise HTTPException(status_code=501, detail="not implemented")


# ================================================================
# F2: GET /events — 查询事件列表（支持 ?status=xxx 过滤）
# ================================================================
@router.get("")
async def list_events(status: EventStatus | None = Query(default=None)):
    # TODO: implement
    raise HTTPException(status_code=501, detail="not implemented")


# ================================================================
# F3: GET /events/{id} — 获取单个事件详情
# ================================================================
@router.get("/{event_id}")
async def get_event(event_id: str):
    # TODO: implement
    raise HTTPException(status_code=501, detail="not implemented")


# ================================================================
# F4: PATCH /events/{id} — 更新事件
# ================================================================
@router.patch("/{event_id}")
async def update_event(event_id: str, req: UpdateEventRequest):
    # TODO: implement
    raise HTTPException(status_code=501, detail="not implemented")


# ================================================================
# F5: DELETE /events/{id} — 删除事件
# ================================================================
@router.delete("/{event_id}", status_code=204)
async def delete_event(event_id: str):
    # TODO: implement
    raise HTTPException(status_code=501, detail="not implemented")


# ================================================================
# F6: POST /events/tick — 推进时间，触发到期事件
# ================================================================
# 注意：本路由必须注册在 GET /events/{event_id} 之前（本文件中
# POST 与 GET 方法互不冲突，但仍保持 tick 声明在动态段之前的习惯），
# 否则 "tick" 会被当作 event_id 解析。
@router.post("/tick")
async def tick(req: TickRequest):
    # TODO: implement
    raise HTTPException(status_code=501, detail="not implemented")
