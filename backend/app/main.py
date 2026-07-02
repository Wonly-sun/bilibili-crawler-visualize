"""FastAPI 入口：初始化、CORS、路由注册、lifespan。"""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.core.logging import setup_logging
from app.models.db import init_db


setup_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """启动建表 + 关闭资源。"""
    await init_db()
    yield


app = FastAPI(
    title="Bilibili 视频爬虫 + 实时可视化",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS：开发环境允许前端两个端口
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 静态文件：本地封面
app.mount(
    "/static/covers",
    StaticFiles(directory=str(settings.resolved_cover_dir)),
    name="covers",
)


@app.get("/")
async def root() -> dict:
    return {
        "name": "bilibili-crawler-visualizer",
        "version": "0.1.0",
        "docs": "/docs",
    }


# 路由
from app.api import health, popular, video, monitor, ws  # noqa: E402

app.include_router(health.router, prefix="/api", tags=["health"])
app.include_router(popular.router, prefix="/api", tags=["popular"])
app.include_router(video.router, prefix="/api", tags=["video"])
app.include_router(monitor.router, prefix="/api", tags=["monitor"])
app.include_router(ws.router, tags=["websocket"])