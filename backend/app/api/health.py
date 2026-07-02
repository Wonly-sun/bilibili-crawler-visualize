"""健康检查端点。"""
from __future__ import annotations

from fastapi import APIRouter

from app.config import settings
from app.core.broadcaster import broadcaster
from app.models.db import AsyncSessionLocal
from app.models.schemas import HealthResponse
from app.services.monitor_manager import monitor_manager
from sqlalchemy import text


router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    db_ready = True
    try:
        async with AsyncSessionLocal() as s:
            await s.execute(text("SELECT 1"))
    except Exception:  # noqa: BLE001
        db_ready = False

    return HealthResponse(
        status="ok" if db_ready else "degraded",
        logged_in=settings.is_logged_in,
        db_ready=db_ready,
        active_monitors=monitor_manager.count(),
        ws_subscribers=broadcaster.total_subscribers(),
    )