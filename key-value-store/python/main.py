"""Key-Value Store API — 应用入口"""

from fastapi import FastAPI
from routes.kv import router as kv_router

app = FastAPI(title="Key-Value Store API", version="1.0.0")

app.include_router(kv_router)


@app.get("/health")
def health_check():
    """健康检查端点 — 确认服务正常运行"""
    return {"status": "ok"}
