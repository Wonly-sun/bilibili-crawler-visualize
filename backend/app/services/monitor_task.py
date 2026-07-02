"""监控任务：单个视频的轮询循环。

节奏：
- 每 stats_interval 秒拉一次 /view（统计）
- 每 online_interval 秒拉一次 /player/online/total（在线）
- 每 comment_interval 秒拉一次 /reply（评论）
- 每 danmaku_interval 秒拉一次 /dm/seg.so（弹幕）

每次拉取后：写库 + 推 WS。
"""
from __future__ import annotations

import asyncio
import logging
from datetime import datetime
from typing import Optional

from sqlalchemy import select
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from app.config import settings
from app.core.broadcaster import broadcaster
from app.models.db import AsyncSessionLocal
from app.models.orm import Comment, Danmaku, MonitorJob, Snapshot, Video
from app.services.bili_client import bili_client
from app.services.danmaku_pb import parse_dm_seg


log = logging.getLogger(__name__)


class MonitorTask:
    """单个视频的监控协程。"""

    def __init__(self, bvid: str) -> None:
        self.bvid = bvid
        self._stop = asyncio.Event()
        self._task: Optional[asyncio.Task] = None
        self._last_stat: Optional[dict] = None
        self._last_cid: int = 0
        self._last_aid: int = 0
        self._max_segment: int = 1
        self._last_reply_rpids: set = set()
        self._last_dm_ids: set = set()
        self._stats_count = 0
        self._dm_count = 0
        self._reply_count = 0

    async def _ensure_video_meta(self) -> bool:
        """首次启动时拿一次完整元信息，得到 cid 和 aid。"""
        async with AsyncSessionLocal() as s:
            row = (await s.execute(select(Video).where(Video.bvid == self.bvid))).scalar_one_or_none()
            if row and row.aid:
                self._last_aid = row.aid
                # 从 popular_cache 同步下来的可能没 cid，先调一次 view
                if not row.cover_local and row.cover_url:
                    pass  # 已在 video 端点中处理

        # 调用 view 拿详细 pages/cid
        result = await bili_client.view(self.bvid)
        if not result.ok or not result.data:
            log.warning("[%s] view 失败 code=%s msg=%s", self.bvid, result.code, result.message)
            return False

        data = result.data
        aid = data.get("aid", 0)
        pages = data.get("pages") or []
        cid = pages[0].get("cid") if pages else 0
        stat = data.get("stat", {})
        self._last_aid = aid
        self._last_cid = cid
        duration = data.get("duration", 0)
        # 估算分段数：每段 6 分钟（360s），最少 1 段
        self._max_segment = max(1, (duration // 360) + 1)

        # 同步元信息到 videos 表
        now = datetime.utcnow()
        async with AsyncSessionLocal() as s:
            async with s.begin():
                row = (await s.execute(select(Video).where(Video.bvid == self.bvid))).scalar_one_or_none()
                if row:
                    row.aid = aid
                    row.last_seen = now
                else:
                    s.add(Video(
                        bvid=self.bvid, aid=aid, title=data.get("title", ""),
                        cover_url=data.get("pic", ""), duration=duration,
                        pubdate=data.get("pubdate", 0), tname=data.get("tname", ""),
                        owner_mid=(data.get("owner") or {}).get("mid", 0),
                        owner_name=(data.get("owner") or {}).get("name", ""),
                        owner_face=(data.get("owner") or {}).get("face", ""),
                        first_seen=now, last_seen=now,
                    ))
                self._last_stat = stat
        log.info("[%s] meta ready aid=%s cid=%s seg=%s", self.bvid, aid, cid, self._max_segment)
        return True

    async def _tick_stats(self) -> None:
        """拉统计快照。"""
        result = await bili_client.view(self.bvid)
        if not result.ok or not result.data:
            return
        stat = result.data.get("stat", {}) or {}
        ts = datetime.utcnow()
        # 在线人数单独拉
        online_val = 0
        if self._last_aid:
            try:
                on = await bili_client.online(self.bvid, self._last_aid)
                if on.ok and isinstance(on.data, dict):
                    online_val = int(on.data.get("total", 0) or 0)
            except Exception:  # noqa: BLE001
                pass

        row = Snapshot(
            bvid=self.bvid, ts=ts,
            play=int(stat.get("view", 0)),
            danmaku=int(stat.get("danmaku", 0)),
            reply=int(stat.get("reply", 0)),
            like_=int(stat.get("like", 0)),
            coin=int(stat.get("coin", 0)),
            favorite=int(stat.get("favorite", 0)),
            share=int(stat.get("share", 0)),
            online=online_val,
        )
        async with AsyncSessionLocal() as s:
            async with s.begin():
                s.add(row)
                # 更新 monitor_jobs 计数
                job = (await s.execute(select(MonitorJob).where(MonitorJob.bvid == self.bvid))).scalar_one_or_none()
                if job:
                    job.total_snapshots = (job.total_snapshots or 0) + 1
                    job.last_error = None
        self._stats_count += 1
        self._last_stat = stat

        await broadcaster.publish(self.bvid, {
            "type": "snapshot",
            "payload": {
                "ts": ts.isoformat(),
                "play": row.play, "danmaku": row.danmaku, "reply": row.reply,
                "like": row.like_, "coin": row.coin, "favorite": row.favorite,
                "share": row.share, "online": row.online,
            }
        })

    async def _tick_comments(self) -> None:
        """拉评论（仅最新页，避免风暴）。支持自适应退避：被风控时拉长间隔到 5 分钟。"""
        if not self._last_aid:
            return
        # 自适应退避：连续失败则把 comment_interval 临时翻倍，最长 5 分钟
        interval_attr = "_comment_interval"
        current_interval = getattr(self, interval_attr, settings.comment_interval)
        # 把瞬时间隔临时放大（供下次 _run 循环判断）
        if current_interval != settings.comment_interval:
            setattr(self, interval_attr, current_interval)
        result = await bili_client.reply(self._last_aid, pn=1, ps=30, sort=2)
        if not result.ok:
            # 失败 → 退避翻倍，最长 300s
            new_interval = min(current_interval * 2, 300)
            setattr(self, interval_attr, new_interval)
            log.warning("[%s] 评论拉取失败 code=%s → 退避到 %ss",
                        self.bvid, result.code, new_interval)
            await broadcaster.publish(self.bvid, {
                "type": "health",
                "payload": {"ok": False, "msg": f"评论 code={result.code} · 已退避到 {new_interval}s", "degraded": True},
            })
            return

        # 成功 → 复位退避
        if current_interval != settings.comment_interval:
            log.info("[%s] 评论恢复 → 复位间隔 %ss", self.bvid, settings.comment_interval)
            setattr(self, interval_attr, settings.comment_interval)

        replies = ((result.data or {}).get("replies") or [])
        new_items = []
        for r in replies:
            rpid = r.get("rpid")
            if not rpid or rpid in self._last_reply_rpids:
                continue
            self._last_reply_rpids.add(rpid)
            member = r.get("member") or {}
            content = (r.get("content") or {}).get("message", "")
            new_items.append({
                "rpid": rpid, "parent": r.get("parent", 0), "root": r.get("root", 0),
                "mid": member.get("mid", 0), "uname": member.get("uname", ""),
                "avatar": member.get("avatar", ""), "message": content,
                "like": int(r.get("like", 0)), "ctime": int(r.get("ctime", 0)),
            })

        if not new_items:
            return

        now = datetime.utcnow()
        async with AsyncSessionLocal() as s:
            async with s.begin():
                for c in new_items:
                    stmt = sqlite_insert(Comment).values(
                        rpid=c["rpid"], bvid=self.bvid, parent=c["parent"], root=c["root"],
                        mid=c["mid"], uname=c["uname"], avatar=c["avatar"],
                        message=c["message"], like_=c["like"], ctime=c["ctime"],
                        fetched_at=now,
                    ).on_conflict_do_update(
                        index_elements=[Comment.rpid],
                        set_={"like_": c["like"]},
                    )
                    await s.execute(stmt)
                job = (await s.execute(select(MonitorJob).where(MonitorJob.bvid == self.bvid))).scalar_one_or_none()
                if job:
                    job.total_comments = (job.total_comments or 0) + len(new_items)
        self._reply_count += len(new_items)

        await broadcaster.publish(self.bvid, {
            "type": "comment",
            "payload": [
                {**c, "bvid": self.bvid, "fetched_at": now.isoformat()} for c in new_items
            ],
        })

    async def _tick_danmaku(self) -> None:
        """拉弹幕：每段轮询一次。M5 解析。"""
        if not self._last_cid:
            return
        # 每次轮询一段，避免压力
        seg = ((self._stats_count // 1) % self._max_segment) + 1
        result = await bili_client.dm_seg(self._last_cid, seg)
        if not result.ok or not result.data:
            await broadcaster.publish(self.bvid, {
                "type": "health",
                "payload": {"ok": False, "msg": f"danmaku code={result.code}", "degraded": result.degraded},
            })
            return

        items = parse_dm_seg(result.data)
        new_items = []
        for it in items:
            if it["id"] in self._last_dm_ids:
                continue
            self._last_dm_ids.add(it["id"])
            new_items.append(it)

        if not new_items:
            return

        now = datetime.utcnow()
        async with AsyncSessionLocal() as s:
            async with s.begin():
                for it in new_items:
                    s.add(Danmaku(
                        bvid=self.bvid, cid=self._last_cid,
                        progress_ms=it["progress"], send_time=it["ctime"],
                        user_hash=it.get("user_hash", ""), content=it["content"],
                        fetched_at=now,
                    ))
                job = (await s.execute(select(MonitorJob).where(MonitorJob.bvid == self.bvid))).scalar_one_or_none()
                if job:
                    job.total_danmaku = (job.total_danmaku or 0) + len(new_items)
        self._dm_count += len(new_items)

        await broadcaster.publish(self.bvid, {
            "type": "danmaku",
            "payload": [
                {**it, "bvid": self.bvid, "cid": self._last_cid, "fetched_at": now.isoformat()} for it in new_items
            ],
        })

    async def _run(self) -> None:
        log.info("[%s] monitor started", self.bvid)
        if not await self._ensure_video_meta():
            await self._mark_error("view init failed")
            return

        # 不同节奏的循环
        stats_every = settings.stats_interval
        online_every = settings.online_interval
        dm_every = settings.danmaku_interval
        # comment_every 是动态的：_tick_comments 失败时退避，最长 5 分钟

        # 用独立计时器避免漂移
        last_stats = last_comment = last_dm = 0.0
        loop = asyncio.get_event_loop()

        while not self._stop.is_set():
            now = loop.time()
            try:
                if now - last_stats >= stats_every:
                    await self._tick_stats()
                    last_stats = now
                comment_every = getattr(self, "_comment_interval", settings.comment_interval)
                if now - last_comment >= comment_every:
                    await self._tick_comments()
                    last_comment = now
                if now - last_dm >= dm_every:
                    await self._tick_danmaku()
                    last_dm = now
            except asyncio.CancelledError:
                break
            except Exception as e:  # noqa: BLE001
                log.exception("[%s] tick error", self.bvid)
                await self._mark_error(str(e))

            try:
                await asyncio.wait_for(self._stop.wait(), timeout=1.0)
                break
            except asyncio.TimeoutError:
                pass

        log.info("[%s] monitor stopped (stats=%s dm=%s reply=%s)",
                 self.bvid, self._stats_count, self._dm_count, self._reply_count)

    async def _mark_error(self, msg: str) -> None:
        async with AsyncSessionLocal() as s:
            async with s.begin():
                job = (await s.execute(select(MonitorJob).where(MonitorJob.bvid == self.bvid))).scalar_one_or_none()
                if job:
                    job.status = "error"
                    job.last_error = msg[:500]

    async def start(self) -> None:
        if self._task and not self._task.done():
            return
        # 写 monitor_jobs 行
        now = datetime.utcnow()
        async with AsyncSessionLocal() as s:
            async with s.begin():
                stmt = sqlite_insert(MonitorJob).values(
                    bvid=self.bvid, status="running", started_at=now,
                    total_snapshots=0, total_danmaku=0, total_comments=0,
                ).on_conflict_do_update(
                    index_elements=[MonitorJob.bvid],
                    set_={"status": "running", "started_at": now, "stopped_at": None, "last_error": None},
                )
                await s.execute(stmt)
        self._task = asyncio.create_task(self._run())

    async def stop(self) -> None:
        self._stop.set()
        if self._task:
            try:
                await asyncio.wait_for(self._task, timeout=5.0)
            except asyncio.TimeoutError:
                self._task.cancel()
        async with AsyncSessionLocal() as s:
            async with s.begin():
                job = (await s.execute(select(MonitorJob).where(MonitorJob.bvid == self.bvid))).scalar_one_or_none()
                if job:
                    job.status = "stopped"
                    job.stopped_at = datetime.utcnow()