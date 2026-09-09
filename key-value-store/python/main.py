"""Key-Value Store API — 应用入口"""

import os

from fastapi import FastAPI
from pydantic import BaseModel

from routes.kv import router as kv_router

app = FastAPI(title="Key-Value Store API", version="1.0.0")

app.include_router(kv_router)


@app.get("/health")
def health_check():
    """健康检查端点 — 确认服务正常运行"""
    return {"status": "ok"}


class ClockRequest(BaseModel):
    """时钟注入请求体。time 为 Unix 秒（整数或浮点），null 恢复真实时钟。"""
    time: float | None = None


@app.put("/__test__/clock")
def set_test_clock(req: ClockRequest):
    """测试支持端点 — 注入/清除 KV_CLOCK 确定性时钟

    供验收测试在运行时推进存储层时钟（TTL 测试无需 sleep）。
    属于预置测试基础设施，请勿删除。
    """
    if req.time is None:
        os.environ.pop("KV_CLOCK", None)
    else:
        os.environ["KV_CLOCK"] = str(req.time)
    return {"kv_clock": os.environ.get("KV_CLOCK")}
