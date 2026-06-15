"""任务路由处理器

TODO: 请参考 FEATURES.md 中的功能需求和存储层接口，补全以下路由。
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
    # TODO: 解析 CreateTaskRequest
    # TODO: 校验 title 不为空
    # TODO: 调用 store.create_task()
    # TODO: 返回 201 + Task JSON
    raise HTTPException(status_code=501, detail="not implemented")


# ================================================================
# F2: GET /tasks — 查询任务列表
# F3: GET /tasks?status=xxx — 按状态过滤
# ================================================================
@router.get("")
async def list_tasks():
    # TODO: 读取查询参数 status
    # TODO: 如果提供了 status，校验是否为合法值；非法则返回 400
    # TODO: 调用 store.list_tasks()
    # TODO: 返回 200 + 任务数组
    raise HTTPException(status_code=501, detail="not implemented")


# ================================================================
# F4: GET /tasks/{id} — 获取单个任务
# ================================================================
@router.get("/{task_id}")
async def get_task(task_id: str):
    # TODO: 调用 store.get_task()
    # TODO: 不存在返回 404
    # TODO: 存在返回 200 + Task JSON
    raise HTTPException(status_code=501, detail="not implemented")


# ================================================================
# F5: PATCH /tasks/{id}/status — 更新任务状态
# ================================================================
@router.patch("/{task_id}/status")
async def update_status(task_id: str):
    # TODO: 解析 UpdateStatusRequest
    # TODO: 调用 store.update_status()
    # TODO: 不存在返回 404
    # TODO: 成功返回 200 + 更新后的 Task JSON
    raise HTTPException(status_code=501, detail="not implemented")


# ================================================================
# F6: DELETE /tasks/{id} — 删除任务
# ================================================================
@router.delete("/{task_id}", status_code=204)
async def delete_task(task_id: str):
    # TODO: 调用 store.delete_task()
    # TODO: 不存在返回 404
    # TODO: 成功返回 204 No Content
    raise HTTPException(status_code=501, detail="not implemented")
