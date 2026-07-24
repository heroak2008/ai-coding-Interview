"""事件路由处理器
"""

from fastapi import APIRouter, HTTPException, Query

from models.event import CreateEventRequest, EventStatus, UpdateEventRequest, TickRequest
from storage.store import store

router = APIRouter(prefix="/events", tags=["events"])


# ================================================================
# F1: POST /events — 创建事件
# ================================================================
@router.post("", status_code=201)
async def create_event():
    # TODO: implement
    raise HTTPException(status_code=501, detail="not implemented")


# ================================================================
# F2: GET /events — 查询事件列表
# F3: GET /events?status=xxx — 按状态过滤
# ================================================================
@router.get("")
async def list_events():
    # TODO: implement
    raise HTTPException(status_code=501, detail="not implemented")


# ================================================================
# F4: GET /events/{id} — 获取单个事件
# ================================================================
@router.get("/{event_id}")
async def get_event(event_id: str):
    # TODO: implement
    raise HTTPException(status_code=501, detail="not implemented")


# ================================================================
# F5: PATCH /events/{id} — 更新事件
# ================================================================
@router.patch("/{event_id}")
async def update_event(event_id: str):
    # TODO: implement
    raise HTTPException(status_code=501, detail="not implemented")


# ================================================================
# F6: DELETE /events/{id} — 删除事件
# ================================================================
@router.delete("/{event_id}", status_code=204)
async def delete_event(event_id: str):
    # TODO: implement
    raise HTTPException(status_code=501, detail="not implemented")


# ================================================================
# F7: POST /events/tick — 推进时间，触发到期事件
# ================================================================
@router.post("/tick")
async def tick():
    # TODO: implement
    raise HTTPException(status_code=501, detail="not implemented")