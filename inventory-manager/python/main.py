"""Inventory Manager API — 应用入口"""

from fastapi import FastAPI
from routes.items import router as items_router

app = FastAPI(title="Inventory Manager API", version="1.0.0")

app.include_router(items_router)


@app.get("/health")
def health_check():
    """健康检查端点 — 确认服务正常运行"""
    return {"status": "ok"}