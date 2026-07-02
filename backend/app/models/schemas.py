"""Pydantic 模型 — 接口的请求/响应 schema。"""
from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str = "ok"
    logged_in: bool
    db_ready: bool
    active_monitors: int
    ws_subscribers: int


class VideoMeta(BaseModel):
    bvid: str
    aid: int
    title: str
    desc: Optional[str] = ""
    cover_url: str
    cover_local: Optional[str] = None
    duration: int
    pubdate: int
    tname: Optional[str] = ""
    owner_mid: Optional[int] = 0
    owner_name: Optional[str] = ""
    owner_face: Optional[str] = ""


class PopularItem(BaseModel):
    rank: int
    bvid: str
    title: str
    pic: str
    cover_local: Optional[str] = None
    play: int
    like: int = 0
    author: str
    duration: int
    pubdate: int
    tname: Optional[str] = ""


class PopularResponse(BaseModel):
    items: List[PopularItem]
    fetched_at: datetime
    cached: bool


class SnapshotItem(BaseModel):
    id: int
    bvid: str
    ts: datetime
    play: int
    danmaku: int
    reply: int
    like: int
    coin: int
    favorite: int
    share: int
    online: int


class MonitorStartRequest(BaseModel):
    bvid: str = Field(..., min_length=2, max_length=20)


class MonitorStartResponse(BaseModel):
    bvid: str
    status: str
    started_at: datetime


class MonitorStatus(BaseModel):
    bvid: str
    status: str
    started_at: Optional[datetime] = None
    stopped_at: Optional[datetime] = None
    last_error: Optional[str] = None
    total_snapshots: int = 0
    total_danmaku: int = 0
    total_comments: int = 0


class DanmakuItem(BaseModel):
    id: int
    bvid: str
    cid: int
    progress_ms: int
    send_time: int
    user_hash: Optional[str] = ""
    content: str
    fetched_at: datetime


class CommentItem(BaseModel):
    rpid: int
    bvid: str
    parent: int
    root: int
    mid: int
    uname: str
    avatar: Optional[str] = ""
    message: str
    like: int
    ctime: int
    fetched_at: datetime


class WordCloudItem(BaseModel):
    word: str
    weight: int


class ErrorResponse(BaseModel):
    code: int
    message: str