"""监控相关 REST 端点。"""
from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import desc, select

from app.models.db import AsyncSessionLocal
from app.models.orm import Comment, Danmaku, MonitorJob, Snapshot
from app.models.schemas import (
    CommentItem,
    DanmakuItem,
    MonitorStartRequest,
    MonitorStartResponse,
    MonitorStatus,
    SnapshotItem,
    WordCloudItem,
)
from app.services.monitor_manager import monitor_manager
from app.services.wordcloud import extract_words


router = APIRouter()


@router.post("/monitor/start", response_model=MonitorStartResponse)
async def start_monitor(req: MonitorStartRequest) -> MonitorStartResponse:
    bvid = req.bvid.strip()
    if not bvid.startswith("BV") or len(bvid) != 12:
        raise HTTPException(status_code=400, detail=f"非法 bvid: {bvid}")
    task = await monitor_manager.start(bvid)
    return MonitorStartResponse(bvid=bvid, status="running", started_at=datetime.utcnow())


@router.post("/monitor/stop")
async def stop_monitor(req: MonitorStartRequest) -> dict:
    bvid = req.bvid.strip()
    ok = await monitor_manager.stop(bvid)
    return {"bvid": bvid, "stopped": ok}


@router.get("/monitor/{bvid}/status", response_model=MonitorStatus)
async def monitor_status(bvid: str) -> MonitorStatus:
    bvid = bvid.strip()
    async with AsyncSessionLocal() as s:
        row = (await s.execute(select(MonitorJob).where(MonitorJob.bvid == bvid))).scalar_one_or_none()
    if not row:
        raise HTTPException(status_code=404, detail=f"监控任务不存在: {bvid}")
    running = monitor_manager.get(bvid) is not None
    return MonitorStatus(
        bvid=bvid,
        status="running" if running else row.status,
        started_at=row.started_at,
        stopped_at=row.stopped_at,
        last_error=row.last_error,
        total_snapshots=row.total_snapshots or 0,
        total_danmaku=row.total_danmaku or 0,
        total_comments=row.total_comments or 0,
    )


@router.get("/monitor/list")
async def list_monitors() -> dict:
    """列出当前所有运行中的监控。"""
    bvids = monitor_manager.list_bvids()
    return {
        "running": bvids,
        "count": len(bvids),
    }


@router.get("/monitor/{bvid}/snapshots", response_model=List[SnapshotItem])
async def list_snapshots(
    bvid: str,
    limit: int = Query(720, ge=1, le=2000),
) -> List[SnapshotItem]:
    bvid = bvid.strip()
    async with AsyncSessionLocal() as s:
        rows = (await s.execute(
            select(Snapshot)
            .where(Snapshot.bvid == bvid)
            .order_by(desc(Snapshot.ts))
            .limit(limit)
        )).scalars().all()
    return [
        SnapshotItem(
            id=r.id, bvid=r.bvid, ts=r.ts,
            play=r.play or 0, danmaku=r.danmaku or 0, reply=r.reply or 0,
            like=r.like_ or 0, coin=r.coin or 0, favorite=r.favorite or 0,
            share=r.share or 0, online=r.online or 0,
        )
        for r in rows
    ]


@router.get("/monitor/{bvid}/danmaku", response_model=List[DanmakuItem])
async def list_danmaku(
    bvid: str,
    page: int = Query(1, ge=1),
    size: int = Query(50, ge=1, le=200),
) -> List[DanmakuItem]:
    bvid = bvid.strip()
    offset = (page - 1) * size
    async with AsyncSessionLocal() as s:
        rows = (await s.execute(
            select(Danmaku)
            .where(Danmaku.bvid == bvid)
            .order_by(desc(Danmaku.send_time))
            .limit(size).offset(offset)
        )).scalars().all()
    return [
        DanmakuItem(
            id=r.id, bvid=r.bvid, cid=r.cid or 0,
            progress_ms=r.progress_ms or 0,
            send_time=r.send_time or 0,
            user_hash=r.user_hash or "",
            content=r.content or "",
            fetched_at=r.fetched_at or datetime.utcnow(),
        )
        for r in rows
    ]


@router.get("/monitor/{bvid}/comments", response_model=List[CommentItem])
async def list_comments(
    bvid: str,
    page: int = Query(1, ge=1),
    size: int = Query(30, ge=1, le=100),
    sort: str = Query("ctime", regex="^(ctime|like)$"),
) -> List[CommentItem]:
    bvid = bvid.strip()
    offset = (page - 1) * size
    order_col = Comment.ctime if sort == "ctime" else Comment.like_
    async with AsyncSessionLocal() as s:
        rows = (await s.execute(
            select(Comment)
            .where(Comment.bvid == bvid)
            .order_by(desc(order_col))
            .limit(size).offset(offset)
        )).scalars().all()
    return [
        CommentItem(
            rpid=r.rpid, bvid=r.bvid, parent=r.parent or 0, root=r.root or 0,
            mid=r.mid or 0, uname=r.uname or "", avatar=r.avatar or "",
            message=r.message or "", like=r.like_ or 0,
            ctime=r.ctime or 0, fetched_at=r.fetched_at or datetime.utcnow(),
        )
        for r in rows
    ]


@router.get("/monitor/{bvid}/wordcloud", response_model=List[WordCloudItem])
async def wordcloud(
    bvid: str,
    top: int = Query(150, ge=10, le=500),
    source: str = Query("both", regex="^(danmaku|comments|both)$"),
) -> List[WordCloudItem]:
    """弹幕 + 评论词频合并统计。"""
    bvid = bvid.strip()
    texts: List[str] = []
    async with AsyncSessionLocal() as s:
        if source in ("danmaku", "both"):
            rows = (await s.execute(
                select(Danmaku.content).where(Danmaku.bvid == bvid).limit(5000)
            )).scalars().all()
            texts.extend(rows)
        if source in ("comments", "both"):
            rows = (await s.execute(
                select(Comment.message).where(Comment.bvid == bvid).limit(2000)
            )).scalars().all()
            texts.extend(rows)
    return [WordCloudItem(**it) for it in extract_words(texts, top=top)]