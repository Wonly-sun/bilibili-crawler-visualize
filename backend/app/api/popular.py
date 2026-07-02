"""热门视频端点。"""
from __future__ import annotations

from fastapi import APIRouter, Query

from app.models.schemas import PopularResponse
from app.services.popular_cache import get_popular


router = APIRouter()


@router.get("/popular", response_model=PopularResponse)
async def list_popular(limit: int = Query(20, ge=1, le=50)) -> PopularResponse:
    items, cached = await get_popular(limit=limit)
    from datetime import datetime

    return PopularResponse(items=items, fetched_at=datetime.utcnow(), cached=cached)


@router.post("/popular/refresh", response_model=PopularResponse)
async def refresh_popular(limit: int = Query(20, ge=1, le=50)) -> PopularResponse:
    """强制刷新热门缓存，跳过 TTL。"""
    items, cached = await get_popular(limit=limit, force_refresh=True)
    from datetime import datetime

    return PopularResponse(items=items, fetched_at=datetime.utcnow(), cached=cached)