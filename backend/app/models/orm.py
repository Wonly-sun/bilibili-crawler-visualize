"""SQLAlchemy ORM 模型 — 6 张表：videos, snapshots, danmaku, comments, popular_cache, monitor_jobs."""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    pass


class Video(Base):
    """视频元信息，主键 bvid。"""

    __tablename__ = "videos"

    bvid = Column(String(20), primary_key=True)
    aid = Column(Integer, index=True)
    title = Column(String(500))
    desc = Column(Text)
    cover_url = Column(String(500))
    cover_local = Column(String(500))  # data/covers/{bvid}.jpg 相对路径
    duration = Column(Integer)
    pubdate = Column(Integer)
    tname = Column(String(50))  # 分区名
    owner_mid = Column(BigInteger)
    owner_name = Column(String(100))
    owner_face = Column(String(500))
    first_seen = Column(DateTime, default=datetime.utcnow)
    last_seen = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Snapshot(Base):
    """每 N 秒一次的统计快照。"""

    __tablename__ = "snapshots"

    id = Column(Integer, primary_key=True, autoincrement=True)
    bvid = Column(String(20), ForeignKey("videos.bvid"), index=True)
    ts = Column(DateTime, default=datetime.utcnow, index=True)
    play = Column(Integer, default=0)
    danmaku = Column(Integer, default=0)
    reply = Column(Integer, default=0)
    like_ = Column("like", Integer, default=0)
    coin = Column(Integer, default=0)
    favorite = Column(Integer, default=0)
    share = Column(Integer, default=0)
    online = Column(Integer, default=0)

    __table_args__ = (Index("ix_snapshots_bvid_ts", "bvid", "ts"),)


class Danmaku(Base):
    """单条弹幕。"""

    __tablename__ = "danmaku"

    id = Column(Integer, primary_key=True, autoincrement=True)
    bvid = Column(String(20), ForeignKey("videos.bvid"), index=True)
    cid = Column(BigInteger, index=True)
    progress_ms = Column(Integer)
    send_time = Column(Integer)  # unix epoch
    user_hash = Column(String(40))
    content = Column(Text)
    fetched_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (Index("ix_danmaku_bvid_send", "bvid", "send_time"),)


class Comment(Base):
    """单条评论（顶层 + 回复均存，parent 区分）。"""

    __tablename__ = "comments"

    rpid = Column(BigInteger, primary_key=True)
    bvid = Column(String(20), ForeignKey("videos.bvid"), index=True)
    parent = Column(BigInteger)
    root = Column(BigInteger)
    mid = Column(BigInteger)
    uname = Column(String(100))
    avatar = Column(String(500))
    message = Column(Text)
    like_ = Column("like", Integer, default=0)
    ctime = Column(Integer, index=True)
    fetched_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (Index("ix_comments_bvid_ctime", "bvid", "ctime"),)


class PopularCache(Base):
    """热门榜单缓存（按 rank 排序）。"""

    __tablename__ = "popular_cache"

    rank = Column(Integer, primary_key=True)
    bvid = Column(String(20), ForeignKey("videos.bvid"), index=True)
    title = Column(String(500))
    pic = Column(String(500))
    play = Column(Integer)
    like_ = Column("like", Integer)
    author = Column(String(100))
    duration = Column(Integer)
    pubdate = Column(Integer)
    tname = Column(String(50))
    fetched_at = Column(DateTime, default=datetime.utcnow)


class MonitorJob(Base):
    """监控任务运行状态。"""

    __tablename__ = "monitor_jobs"

    bvid = Column(String(20), primary_key=True)
    status = Column(String(20), default="running")  # running | stopped | error
    started_at = Column(DateTime, default=datetime.utcnow)
    stopped_at = Column(DateTime)
    last_error = Column(String(500))
    total_snapshots = Column(Integer, default=0)
    total_danmaku = Column(Integer, default=0)
    total_comments = Column(Integer, default=0)


class SnapshotArchive(Base):
    """长期归档表（超过 720 行的旧快照搬到这里）。"""

    __tablename__ = "snapshots_archive"

    id = Column(Integer, primary_key=True, autoincrement=True)
    bvid = Column(String(20), index=True)
    ts = Column(DateTime, index=True)
    play = Column(Integer)
    danmaku = Column(Integer)
    reply = Column(Integer)
    like_ = Column("like", Integer)
    coin = Column(Integer)
    favorite = Column(Integer)
    share = Column(Integer)
    online = Column(Integer)