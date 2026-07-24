"""闲置转让 API — 应用入口"""

from fastapi import FastAPI
from routes.items import router as items_router

app = FastAPI(title="Secondhand Market API", version="1.0.0")

app.include_router(items_router)


@app.get("/health")
def health_check():
    return {"status": "ok"}