"""URL Shortener API — 应用入口"""

from fastapi import FastAPI
from routes.links import router as links_router

app = FastAPI(title="URL Shortener API", version="1.0.0")


@app.get("/health")
def health_check():
    """健康检查端点 — 确认服务正常运行。

    注意：必须在 include_router 之前注册，否则会被 /{code} 重定向路由抢占。
    """
    return {"status": "ok"}


app.include_router(links_router)
