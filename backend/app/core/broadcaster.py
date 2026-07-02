"""WebSocket 广播器：每 bvid 一个 pub/sub topic，订阅者用 asyncio.Queue。

队列满时 tail-drop（丢最旧）。M6 会接入 WS 路由。
"""
from __future__ import annotations

import asyncio
import json
import logging
import time
from collections import defaultdict
from typing import Any, Dict, Set


log = logging.getLogger(__name__)


class Subscriber:
    """单个 WS 客户端的订阅句柄。"""

    __slots__ = ("queue", "client_id")

    def __init__(self, client_id: str, maxsize: int = 64) -> None:
        self.client_id = client_id
        self.queue: asyncio.Queue = asyncio.Queue(maxsize=maxsize)

    def push(self, msg: Dict[str, Any]) -> None:
        try:
            self.queue.put_nowait(msg)
        except asyncio.QueueFull:
            try:
                self.queue.get_nowait()
            except asyncio.QueueEmpty:
                pass
            try:
                self.queue.put_nowait(msg)
            except asyncio.QueueFull:
                pass


class Broadcaster:
    """每 bvid 主题，多订阅者。"""

    def __init__(self) -> None:
        self._subs: Dict[str, Set[Subscriber]] = defaultdict(set)
        self._lock = asyncio.Lock()

    async def subscribe(self, bvid: str, client_id: str) -> Subscriber:
        sub = Subscriber(client_id)
        async with self._lock:
            self._subs[bvid].add(sub)
        log.debug("subscriber added: %s for %s (total=%d)", client_id, bvid, len(self._subs[bvid]))
        return sub

    async def unsubscribe(self, bvid: str, sub: Subscriber) -> None:
        async with self._lock:
            self._subs.get(bvid, set()).discard(sub)
            if bvid in self._subs and not self._subs[bvid]:
                self._subs.pop(bvid, None)

    async def publish(self, bvid: str, msg: Dict[str, Any]) -> None:
        # 不在锁内序列化，发布很快
        subs = list(self._subs.get(bvid, ()))
        if not subs:
            return
        # 自动补 ts
        if "ts" not in msg:
            msg = {**msg, "ts": int(time.time() * 1000)}
        for sub in subs:
            sub.push(msg)

    def subscriber_count(self, bvid: str) -> int:
        return len(self._subs.get(bvid, ()))

    def total_subscribers(self) -> int:
        return sum(len(s) for s in self._subs.values())


broadcaster = Broadcaster()