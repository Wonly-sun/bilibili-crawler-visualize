"""B 站 API 异步客户端门面。

高层方法：view / online / popular / reply / dm_seg / nav
统一：WBI 签名、自动重试、限流、错误归一化。
"""
from __future__ import annotations

import asyncio
import logging
import random
import time
from dataclasses import dataclass
from typing import Any, Optional

import httpx

from app.config import settings
from app.services.wbi import WbiSigner, _DEFAULT_UA


log = logging.getLogger(__name__)


# 重试条件
RETRY_CODES = {-352, -101, -799, -412}
NETWORK_EXC = (httpx.ConnectError, httpx.ReadTimeout, httpx.RemoteProtocolError)


@dataclass
class BilibiliResult:
    """统一返回结构。"""

    ok: bool
    code: int = 0
    message: str = ""
    data: Any = None
    degraded: bool = False  # 标记降级（如匿名访问受限接口）


class BilibiliClient:
    """单例异步客户端，全局共享连接池。"""

    def __init__(self) -> None:
        self.signer = WbiSigner(
            sessdata=settings.sessdata,
            buvid3=settings.buvid3,
        )
        self._client: Optional[httpx.AsyncClient] = None
        self._last_call_at = 0.0
        self._lock = asyncio.Lock()

    @property
    def is_logged_in(self) -> bool:
        return settings.is_logged_in

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(
                timeout=httpx.Timeout(10.0, connect=5.0),
                follow_redirects=True,
                headers={
                    "User-Agent": _DEFAULT_UA,
                    "Referer": "https://www.bilibili.com/",
                    "Accept": "application/json, text/plain, */*",
                    "Accept-Language": "zh-CN,zh;q=0.9",
                },
            )
        return self._client

    async def close(self) -> None:
        if self._client is not None:
            await self._client.aclose()
            self._client = None

    async def _throttle(self) -> None:
        """根据是否登录决定最小调用间隔。"""
        async with self._lock:
            now = time.monotonic()
            min_interval = 0.2 if self.is_logged_in else 2.0
            wait = min_interval - (now - self._last_call_at)
            if wait > 0:
                await asyncio.sleep(wait + random.uniform(0, 0.1))
            self._last_call_at = time.monotonic()

    async def _request(
        self,
        method: str,
        url: str,
        *,
        params: Optional[dict] = None,
        signed: bool = False,
        extra_headers: Optional[dict] = None,
        max_retries: int = 3,
        raw: bool = False,
    ) -> BilibiliResult:
        """核心请求：限流 → WBI 签名 → 重试 → 错误归一化。"""
        client = await self._get_client()

        if signed and params is not None:
            await self.signer.refresh_keys(client)
            params = self.signer.sign(params)

        headers = dict(extra_headers or {})
        # 始终带上 Cookie（含 SESSDATA / buvid3）
        for k, v in self.signer.cookies().items():
            headers.setdefault(k, v)

        last_err: Optional[str] = None
        for attempt in range(max_retries):
            await self._throttle()
            try:
                resp = await client.request(
                    method, url, params=params, headers=headers
                )
            except NETWORK_EXC as e:
                last_err = f"network: {type(e).__name__}"
                await asyncio.sleep(1.0 * (attempt + 1))
                continue
            except Exception as e:  # noqa: BLE001
                last_err = f"{type(e).__name__}: {e}"
                await asyncio.sleep(1.0 * (attempt + 1))
                continue

            # 收到响应
            if raw:
                return BilibiliResult(
                    ok=resp.status_code == 200,
                    code=resp.status_code,
                    data=resp.content,
                )

            try:
                j = resp.json()
            except Exception as e:  # noqa: BLE001
                last_err = f"json parse: {e}"
                await asyncio.sleep(1.0)
                continue

            code = j.get("code", -1)
            if code == 0:
                return BilibiliResult(ok=True, code=0, message=j.get("message", "0"), data=j.get("data"))

            # 触发刷新 WBI 后重试
            if code in RETRY_CODES:
                last_err = f"code={code} {j.get('message','')}"
                if code == -352:
                    self.signer.invalidate()
                    await self.signer.refresh_keys(client)
                    if signed and params is not None:
                        params = self.signer.sign({k: v for k, v in params.items() if k not in ("wts", "w_rid")})
                        for k, v in self.signer.cookies().items():
                            headers.setdefault(k, v)
                await asyncio.sleep(0.5 + attempt)
                continue

            # 不可重试的业务错误
            degraded = code in (-101, -352, -799) or code != 0
            return BilibiliResult(
                ok=False,
                code=code,
                message=j.get("message", ""),
                data=j.get("data"),
                degraded=degraded,
            )

        return BilibiliResult(ok=False, code=-1, message=f"max retries: {last_err}", degraded=True)

    # ====== 高层 API ======

    async def view(self, bvid: str) -> BilibiliResult:
        """视频元信息 + 统计。"""
        return await self._request(
            "GET",
            "https://api.bilibili.com/x/web-interface/view",
            params={"bvid": bvid},
            signed=True,
        )

    async def online(self, bvid: str, aid: int) -> BilibiliResult:
        """在线观看人数。"""
        return await self._request(
            "GET",
            "https://api.bilibili.com/x/player/online/total",
            params={"bvid": bvid, "cid": aid},  # 注意：实际是 aid，不是 cid
            signed=True,
        )

    async def popular(self, limit: int = 20) -> BilibiliResult:
        """热门视频榜。"""
        return await self._request(
            "GET",
            "https://api.bilibili.com/x/web-interface/popular",
            params={"ps": min(limit, 50), "pn": 1},
            signed=True,
        )

    async def reply(self, oid: int, pn: int = 1, ps: int = 30, sort: int = 2) -> BilibiliResult:
        """评论：type=1 (视频)，sort=2 按时间，sort=3 按热度。"""
        return await self._request(
            "GET",
            "https://api.bilibili.com/x/v2/reply",
            params={"type": 1, "oid": oid, "pn": pn, "ps": ps, "sort": sort},
            signed=True,
        )

    async def dm_seg(self, cid: int, segment_index: int = 1) -> BilibiliResult:
        """弹幕分段（protobuf 二进制）。"""
        return await self._request(
            "GET",
            "https://api.bilibili.com/x/v2/dm/web/seg.so",
            params={"type": 1, "oid": cid, "segment_index": segment_index},
            signed=True,
            raw=True,
        )

    async def page_info(self, bvid: str) -> BilibiliResult:
        """分 P 信息（含 cid）。"""
        return await self._request(
            "GET",
            "https://api.bilibili.com/x/web-interface/view",
            params={"bvid": bvid},
            signed=True,
        )

    async def nav(self) -> BilibiliResult:
        """用户登录态（顺便拉 WBI keys）。"""
        return await self._request(
            "GET",
            "https://api.bilibili.com/x/web-interface/nav",
            params={},
            signed=False,
        )


# 单例
bili_client = BilibiliClient()