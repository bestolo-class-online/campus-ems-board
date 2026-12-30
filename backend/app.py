"""臺中市校園 EMS 網頁儀表盤 - FastAPI 入口。"""

from __future__ import annotations

import logging
import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.ems_client import EMSClient

BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"

# 載入根目錄 .env（若不存在則使用環境變數或預設 mock 模式）
load_dotenv(BASE_DIR / ".env")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

app = FastAPI(
    title="Taichung Campus EMS Dashboard API",
    description="臺中市校園 EMS 唯讀資料代理與網頁儀表盤後端",
    version="0.1.0",
)

cors_raw = os.getenv("CORS_ORIGINS", "http://localhost:8080,http://127.0.0.1:8080")
cors_origins = [origin.strip() for origin in cors_raw.split(",") if origin.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=False,
    allow_methods=["GET"],
    allow_headers=["*"],
)

ems_client = EMSClient()


@app.get("/api/health")
async def health() -> dict:
    """服務健康狀態檢查（不回傳任何敏感憑證）。"""
    pub_cfg = ems_client.get_public_config()
    return {
        "status": "ok",
        "mode": pub_cfg["mode"],
        **ems_client.get_cache_info(),
    }


@app.get("/api/config")
async def config() -> dict:
    """提供前端非敏感顯示設定。"""
    return ems_client.get_public_config()


@app.get("/api/dashboard")
async def dashboard(refresh: bool = Query(False, description="是否忽略快取強制更新")) -> dict:
    """取得儀表盤統一 JSON 資料。"""
    return await ems_client.get_dashboard(force_refresh=refresh)


# 靜態前端檔案（同時支援 /static/... 與根目錄相對路徑 ./styles.css、./app.js）
if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


@app.get("/")
async def index() -> FileResponse:
    """首頁：校園 EMS 網頁儀表盤。"""
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/styles.css")
async def styles_css() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "styles.css", media_type="text/css")


@app.get("/app.js")
async def app_js() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "app.js", media_type="application/javascript")
