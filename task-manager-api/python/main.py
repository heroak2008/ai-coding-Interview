"""Task Manager API — 应用入口"""

from fastapi import FastAPI
from routes.tasks import router as tasks_router

app = FastAPI(title="Task Manager API", version="1.0.0")

app.include_router(tasks_router)


@app.get("/health")
def health_check():
    """健康检查端点 — 确认服务正常运行"""
    return {"status": "ok"}
