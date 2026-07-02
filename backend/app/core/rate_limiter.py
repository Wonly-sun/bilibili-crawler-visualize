"""简单令牌桶限流。"""
from __future__ import annotations

import asyncio
import time


class TokenBucket:
    """异步令牌桶：capacity 个令牌，每 refill_rate 个/秒补充。"""

    def __init__(self, capacity: int = 5, refill_rate: float = 5.0) -> None:
        self.capacity = capacity
        self.refill_rate = refill_rate
        self._tokens = float(capacity)
        self._last = time.monotonic()
        self._lock = asyncio.Lock()

    async def acquire(self, n: int = 1) -> None:
        async with self._lock:
            while True:
                now = time.monotonic()
                delta = now - self._last
                self._tokens = min(self.capacity, self._tokens + delta * self.refill_rate)
                self._last = now
                if self._tokens >= n:
                    self._tokens -= n
                    return
                wait = (n - self._tokens) / self.refill_rate
                await asyncio.sleep(wait)