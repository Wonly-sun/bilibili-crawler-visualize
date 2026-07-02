"""视频元信息端点 + 触发封面下载。"""
from __future__ import annotations

import asyncio
import logging
import re
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, BackgroundTasks, HTTPException
from sqlalchemy import select
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from app.models.db import AsyncSessionLocal
from app.models.orm import Video
from app.models.schemas import VideoMeta
from app.services.bili_client import bili_client
from app.services.cover_downloader import download_cover


log = logging.getLogger(__name__)

router = APIRouter()

_BVID_RE = re.compile(r"^BV[1-9A-HJ-NP-Za-km-z]{10}$")


def _validate_bvid(bvid: str) -> str:
    bvid = (bvid or "").strip()
    if not bvid:
        raise HTTPException(status_code=400, detail="bvid 不能为空")
    # B 站 BV 号区分大小写，绝不能 .upper() —— 否则混合大小写的合法 BV 会被改成全大写，
    # 与 DB 里的记录失配，进而误判本地没有、误调 view()、被 B 站 -404。
    if bvid.startswith("BV"):
        if not _BVID_RE.match(bvid):
            raise HTTPException(status_code=400, detail=f"bvid 格式非法: {bvid}")
        return bvid
    if bvid.lower().startswith("av"):
        raise HTTPException(status_code=400, detail="暂不支持 av 号，请使用 BV 号")
    raise HTTPException(status_code=400, detail=f"无法识别视频 ID: {bvid}")


async def _upsert_video(meta: VideoMeta) -> Video:
    now = datetime.utcnow()
    async with AsyncSessionLocal() as s:
        async with s.begin():
            stmt = sqlite_insert(Video).values(
                bvid=meta.bvid,
                aid=meta.aid,
                title=meta.title,
                desc=meta.desc,
                cover_url=meta.cover_url,
                cover_local=meta.cover_local,
                duration=meta.duration,
                pubdate=meta.pubdate,
                tname=meta.tname,
                owner_mid=meta.owner_mid,
                owner_name=meta.owner_name,
                owner_face=meta.owner_face,
                first_seen=now,
                last_seen=now,
            )
            _exc = stmt.excluded
            stmt = stmt.on_conflict_do_update(
                index_elements=[Video.bvid],
                set_={
                    "title": _exc.title,
                    "cover_url": _exc.cover_url,
                    "cover_local": _exc.cover_local,
                    "duration": _exc.duration,
                    "pubdate": _exc.pubdate,
                    "tname": _exc.tname,
                    "owner_mid": _exc.owner_mid,
                    "owner_name": _exc.owner_name,
                    "owner_face": _exc.owner_face,
                    "last_seen": _exc.last_seen,
                },
            )
            await s.execute(stmt)
        # 读回
        row = (await s.execute(select(Video).where(Video.bvid == meta.bvid))).scalar_one()
        return row


@router.get("/video/{bvid}", response_model=VideoMeta)
async def get_video(bvid: str, background: BackgroundTasks) -> VideoMeta:
    bvid = _validate_bvid(bvid)

    # 先查本地
    async with AsyncSessionLocal() as s:
        local = (await s.execute(select(Video).where(Video.bvid == bvid))).scalar_one_or_none()
        if local:
            # 已有则直接返回，封面后台异步补齐（如缺失）
            if not local.cover_local:
                background.add_task(_download_and_update_cover, bvid, local.cover_url)
            return VideoMeta(
                bvid=local.bvid, aid=local.aid or 0, title=local.title or "",
                desc=local.desc or "", cover_url=local.cover_url or "",
                cover_local=local.cover_local, duration=local.duration or 0,
                pubdate=local.pubdate or 0, tname=local.tname or "",
                owner_mid=local.owner_mid or 0, owner_name=local.owner_name or "",
                owner_face=local.owner_face or "",
            )

    # 调远端
    result = await bili_client.view(bvid)
    if not result.ok or not result.data:
        raise HTTPException(
            status_code=502,
            detail=f"B 站接口失败 code={result.code} msg={result.message}",
        )

    data = result.data
    stat = data.get("stat", {})
    owner = data.get("owner", {})
    # pages 中 cid
    pages = data.get("pages") or []
    cid = pages[0].get("cid") if pages else 0

    cover_url = data.get("pic") or ""
    cover_local = None
    # 同步下载封面（首次请求）
    if cover_url:
        try:
            cover_local = await asyncio.wait_for(download_cover(bvid, cover_url), timeout=15)
        except asyncio.TimeoutError:
            cover_local = None

    meta = VideoMeta(
        bvid=bvid,
        aid=data.get("aid", 0),
        title=data.get("title", ""),
        desc=data.get("desc", ""),
        cover_url=cover_url,
        cover_local=cover_local,
        duration=data.get("duration", 0),
        pubdate=data.get("pubdate", 0),
        tname=data.get("tname", ""),
        owner_mid=owner.get("mid", 0),
        owner_name=owner.get("name", ""),
        owner_face=owner.get("face", ""),
    )

    # 写库
    await _upsert_video(meta)
    return meta


async def _download_and_update_cover(bvid: str, url: Optional[str]) -> None:
    if not url:
        return
    local = await download_cover(bvid, url)
    if not local:
        return
    async with AsyncSessionLocal() as s:
        async with s.begin():
            row = (await s.execute(select(Video).where(Video.bvid == bvid))).scalar_one_or_none()
            if row:
                row.cover_local = local
                row.last_seen = datetime.utcnow()