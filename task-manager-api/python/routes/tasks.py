"""任务路由处理器
"""

from fastapi import APIRouter, HTTPException, Query

from models.task import CreateTaskRequest, TaskStatus, UpdateStatusRequest
from storage.store import store

router = APIRouter(prefix="/tasks", tags=["tasks"])


# ================================================================
# F1: POST /tasks — 创建任务
# ================================================================
@router.post("", status_code=201)
async def create_task():
    # TODO: implement
    raise HTTPException(status_code=501, detail="not implemented")


# ================================================================
# F2: GET /tasks — 查询任务列表
# F3: GET /tasks?status=xxx — 按状态过滤
# ================================================================
@router.get("")
async def list_tasks():
    # TODO: implement
    raise HTTPException(status_code=501, detail="not implemented")


# ================================================================
# F4: GET /tasks/{id} — 获取单个任务
# ================================================================
@router.get("/{task_id}")
async def get_task(task_id: str):
    # TODO: implement
    raise HTTPException(status_code=501, detail="not implemented")


# ================================================================
# F5: PATCH /tasks/{id}/status — 更新任务状态
# ================================================================
@router.patch("/{task_id}/status")
async def update_status(task_id: str):
    # TODO: implement
    raise HTTPException(status_code=501, detail="not implemented")


# ================================================================
# F6: PATCH /tasks/{id} — 更新任务内容（title/description）
# ================================================================
@router.patch("/{task_id}")
async def update_task(task_id: str):
    # TODO: implement
    raise HTTPException(status_code=501, detail="not implemented")


# ================================================================
# F5: DELETE /tasks/{id} — 删除任务
# ================================================================
@router.delete("/{task_id}", status_code=204)
async def delete_task(task_id: str):
    # TODO: implement
    raise HTTPException(status_code=501, detail="not implemented")
