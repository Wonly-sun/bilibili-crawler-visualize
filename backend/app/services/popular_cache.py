"""热门视频列表服务：DB 缓存 + B 站 API + 后台校验。

热路径策略：
- `/api/popular` 立即返回 DB 缓存（哪怕已过期），不阻塞前端
- 当缓存为空或显式 force_refresh 时，拉 B站 popular 写库
- 校验（每个 BV 调一次 view()）**完全后台化**，结果异步清理死 BV
"""
from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timedelta
from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from app.config import settings
from app.models.db import AsyncSessionLocal
from app.models.orm import PopularCache, Video
from app.models.schemas import PopularItem
from app.services.bili_client import bili_client


log = logging.getLogger(__name__)


def _has_local_cover(bvid: str) -> bool:
    """封面文件实际存在时返回 True。"""
    if not bvid:
        return False
    p = settings.resolved_cover_dir / f"{bvid}.jpg"
    return p.exists() and p.stat().st_size > 0


async def _read_cache(limit: int) -> tuple[List[PopularItem], Optional[datetime]]:
    """直接读 DB 缓存，不做 TTL 判断。返回 (items, 最新 fetched_at)。"""
    async with AsyncSessionLocal() as s:
        rows = (await s.execute(
            select(PopularCache).order_by(PopularCache.rank.asc()).limit(limit * 2)
        )).scalars().all()
        items: List[PopularItem] = []
        newest: Optional[datetime] = None
        for r in rows:
            if len(items) >= limit:
                break
            if newest is None or (r.fetched_at and r.fetched_at > newest):
                newest = r.fetched_at
            items.append(
                PopularItem(
                    rank=r.rank,
                    bvid=r.bvid,
                    title=r.title or "",
                    pic=r.pic or "",
                    cover_local=f"/static/covers/{r.bvid}.jpg" if _has_local_cover(r.bvid) else None,
                    play=r.play or 0,
                    like=r.like_ or 0,
                    author=r.author or "",
                    duration=r.duration or 0,
                    pubdate=r.pubdate or 0,
                    tname=r.tname or "",
                )
            )
        return items, newest


async def _is_cache_fresh() -> bool:
    async with AsyncSessionLocal() as s:
        row = (await s.execute(
            select(PopularCache.fetched_at).order_by(PopularCache.rank.asc()).limit(1)
        )).scalar_one_or_none()
        if not row:
            return False
        return (datetime.utcnow() - row) < timedelta(seconds=settings.popular_ttl)


# —— 后台校验（不阻塞 /api/popular） ——

async def _validate_one(bvid: str) -> bool:
    try:
        result = await bili_client.view(bvid)
        if result.code != 0:
            return False
        if not isinstance(result.data, dict):
            return False
        return result.data.get("bvid") == bvid and bool(result.data.get("aid"))
    except Exception:  # noqa: BLE001
        return False


async def _validate_and_clean(stored_bvids: List[str]) -> None:
    """后台任务：并发校验一批 BV id，删除失效的。"""
    if not stored_bvids:
        return
    sem = asyncio.Semaphore(2)  # 比热路径更保守，避免影响 monitor 任务

    async def one(bv: str) -> tuple[str, bool]:
        async with sem:
            return bv, await _validate_one(bv)

    log.info("[popular-bg] 开始后台校验 %d 个 BV", len(stored_bvids))
    try:
        results = await asyncio.gather(*[one(b) for b in stored_bvids])
        invalid = [bv for bv, ok in results if not ok]
        if invalid:
            log.info("[popular-bg] 删除 %d 个失效 BV: %s", len(invalid), invalid[:5])
            async with AsyncSessionLocal() as s:
                async with s.begin():
                    await s.execute(
                        PopularCache.__table__.delete().where(PopularCache.bvid.in_(invalid))
                    )
        log.info("[popular-bg] 校验完成，%d/%d 有效", len(stored_bvids) - len(invalid), len(stored_bvids))
    except Exception as e:  # noqa: BLE001
        log.warning("[popular-bg] 校验异常: %s", e)


def _schedule_validation(bvids: List[str]) -> None:
    """fire-and-forget 起一个后台任务校验。不 await。"""
    try:
        loop = asyncio.get_event_loop()
        loop.create_task(_validate_and_clean(bvids))
    except RuntimeError:
        # 无运行 loop（同步上下文），跳过
        pass


# —— 主入口 ——

async def get_popular(limit: int = 20, force_refresh: bool = False) -> tuple[List[PopularItem], bool]:
    """热路径：永远立即返回缓存（哪怕过期）。force_refresh=True 时同步拉取新数据。

    返回 (items, cached)。
    """
    limit = max(1, min(limit, 50))

    if force_refresh:
        # 用户主动刷新 —— 同步阻塞拉取，但不做并发 view 校验（那个挪到后台）
        return await _fetch_and_store(limit), False

    # 默认：先读缓存（哪怕过期），立刻返回
    cached_items, fetched_at = await _read_cache(limit)
    if cached_items:
        # 缓存过期就触发后台刷新
        if fetched_at is None or (datetime.utcnow() - fetched_at) >= timedelta(seconds=settings.popular_ttl):
            asyncio.create_task(_refresh_in_background(limit))
        return cached_items, True

    # 缓存为空 → 同步拉一次（首次冷启动）
    return await _fetch_and_store(limit), False


async def _refresh_in_background(limit: int) -> None:
    """后台刷新热门列表 + 触发校验。"""
    try:
        await _fetch_and_store(limit)
        # 拉完后校验当前 DB 里的 BV
        async with AsyncSessionLocal() as s:
            rows = (await s.execute(select(PopularCache.bvid).order_by(PopularCache.rank))).scalars().all()
        _schedule_validation(list(rows))
    except Exception as e:  # noqa: BLE001
        log.warning("[popular-bg] refresh failed: %s", e)


async def _fetch_and_store(limit: int) -> List[PopularItem]:
    """调 B站 popular API → 结构化过滤 → 写库。**不做 view 校验**（校验挪后台）。"""
    result = await bili_client.popular(limit=limit)
    if not result.ok or not result.data:
        log.warning("popular 接口失败 code=%s msg=%s", result.code, result.message)
        return []

    raw_list = result.data.get("list", []) if isinstance(result.data, dict) else []
    if not raw_list:
        return []

    # 结构性过滤
    valid_items: List[dict] = []
    for item in raw_list:
        bvid = item.get("bvid") or ""
        aid = item.get("aid", 0) or 0
        title = (item.get("title") or "").strip()
        if not bvid or not bvid.startswith("BV"):
            continue
        if not aid or len(title) < 2:
            continue
        if not (item.get("pic") or "").startswith("http"):
            continue
        valid_items.append(item)

    if not valid_items:
        return []

    items: List[PopularItem] = []
    now = datetime.utcnow()

    async with AsyncSessionLocal() as s:
        async with s.begin():
            await s.execute(PopularCache.__table__.delete())
            for rank, item in enumerate(valid_items[:limit], start=1):
                bvid = item["bvid"]
                title = (item.get("title") or "").strip()[:500]
                pic = item.get("pic") or ""
                stat = item.get("stat") or {}
                owner = item.get("owner") or {}
                duration = item.get("duration", 0)
                aid = item.get("aid", 0) or 0
                if duration > 1e9:
                    duration //= 1000

                stmt = sqlite_insert(PopularCache).values(
                    rank=rank, bvid=bvid, title=title, pic=pic,
                    play=stat.get("view", 0), like_=stat.get("like", 0),
                    author=owner.get("name", ""), duration=duration,
                    pubdate=item.get("pubdate", 0), tname=item.get("tname", ""),
                    fetched_at=now,
                )
                _exc = stmt.excluded
                stmt = stmt.on_conflict_do_update(
                    index_elements=[PopularCache.rank],
                    set_={
                        "bvid": _exc.bvid, "title": _exc.title, "pic": _exc.pic,
                        "play": _exc.play, "like": _exc["like"],
                        "author": _exc.author, "duration": _exc.duration,
                        "pubdate": _exc.pubdate, "tname": _exc.tname,
                        "fetched_at": _exc.fetched_at,
                    },
                )
                await s.execute(stmt)

                vstmt = sqlite_insert(Video).values(
                    bvid=bvid, aid=aid, title=title, cover_url=pic,
                    duration=duration, pubdate=item.get("pubdate", 0),
                    tname=item.get("tname", ""),
                    owner_mid=owner.get("mid", 0),
                    owner_name=owner.get("name", ""),
                    owner_face=owner.get("face", ""),
                    first_seen=now, last_seen=now,
                )
                vstmt = vstmt.on_conflict_do_update(
                    index_elements=[Video.bvid],
                    set_={
                        "title": vstmt.excluded.title, "cover_url": vstmt.excluded.cover_url,
                        "duration": vstmt.excluded.duration, "pubdate": vstmt.excluded.pubdate,
                        "tname": vstmt.excluded.tname,
                        "owner_mid": vstmt.excluded.owner_mid,
                        "owner_name": vstmt.excluded.owner_name,
                        "owner_face": vstmt.excluded.owner_face,
                        "last_seen": vstmt.excluded.last_seen,
                    },
                )
                await s.execute(vstmt)

                items.append(
                    PopularItem(
                        rank=rank, bvid=bvid, title=title, pic=pic,
                        cover_local=f"/static/covers/{bvid}.jpg" if _has_local_cover(bvid) else None,
                        play=stat.get("view", 0), like=stat.get("like", 0),
                        author=owner.get("name", ""), duration=duration,
                        pubdate=item.get("pubdate", 0), tname=item.get("tname", ""),
                    )
                )

    return items