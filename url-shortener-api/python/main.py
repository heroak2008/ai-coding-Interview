"""URL Shortener API — 应用入口"""

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from routes.links import router as links_router

app = FastAPI(title="URL Shortener API", version="1.0.0")


class SeedRequest(BaseModel):
    """测试端点请求体：seed 为非负整数，null 恢复默认起点"""

    seed: int | None = None


@app.get("/health")
def health_check():
    """健康检查端点 — 确认服务正常运行。

    注意：必须在 include_router 之前注册，否则会被 /{code} 重定向路由抢占。
    """
    return {"status": "ok"}


@app.put("/__test__/seed")
def test_seed(body: SeedRequest):
    """测试支持端点（预置，非候选人任务）：重置短码计数器起点。

    body {"seed": 1000} 注入起点，{"seed": null} 恢复 SHORTENER_SEED
    环境变量/默认起点。供 HTTP 验收测试使短码序列可预期，请勿删除。
    """
    from storage.linkstore import store

    if body.seed is not None and body.seed < 0:
        return JSONResponse(
            status_code=400,
            content={"error": "seed must be a non-negative integer"},
        )
    return {"seed": store.reseed(body.seed)}


app.include_router(links_router)
