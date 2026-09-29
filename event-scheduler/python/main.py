"""Event Scheduler API — 应用入口"""

from fastapi import FastAPI
from routes.events import router as events_router

app = FastAPI(title="Event Scheduler API", version="1.0.0")

app.include_router(events_router)


@app.get("/health")
def health_check():
    """健康检查端点 — 确认服务正常运行"""
    return {"status": "ok"}