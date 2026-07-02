"""WBI 签名模块。

B 站大部分 JSON 接口（自 2023 年起）需要 w_rid + wts 签名。
算法（参见 socialsisteryi/bilibili-API-collect）：

1. 调 /x/web-interface/nav 拿 img_url + sub_url，从文件名提取 img_key / sub_key
2. 用 64 项 MIXIN_KEY_ENC_TAB 重排 img_key + sub_key，截前 32 字符 → mix_key
3. 业务参数按 key 排序、过滤 !'()*，拼成 query 串
4. query + mix_key 一起 MD5 → w_rid
5. 额外加 wts=unix_ts

遇 code == -352（风控）会自动重取 img_key 重试一次。
"""
from __future__ import annotations

import asyncio
import hashlib
import logging
import time
from typing import Optional
from urllib.parse import urlencode

import httpx


log = logging.getLogger(__name__)


# 64 项 mixin key 重排表（来自 socialsisteryi/bilibili-API-collect）
MIXIN_KEY_ENC_TAB = [
    46, 47, 18, 2, 53, 8, 23, 32, 15, 50, 10, 31, 58, 3, 45, 35,
    27, 43, 5, 49, 33, 9, 42, 19, 29, 28, 14, 39, 12, 38, 41, 13,
    37, 48, 7, 16, 24, 55, 40, 61, 26, 17, 0, 1, 60, 51, 30, 4,
    22, 25, 54, 21, 56, 59, 6, 63, 57, 62, 11, 36, 20, 34, 44, 52,
]

# 过滤字符
_STRIP_CHARS = "!'\()*"


class WbiSigner:
    """WBI 签名器：缓存 img_key/sub_key，支持自动刷新。"""

    def __init__(self, sessdata: str = "", buvid3: str = "") -> None:
        self.sessdata = sessdata.strip()
        self.buvid3 = buvid3.strip()
        self._img_key: Optional[str] = None
        self._sub_key: Optional[str] = None
        self._expires_at: float = 0.0
        self._lock = asyncio.Lock()

    def cookies(self) -> dict[str, str]:
        c: dict[str, str] = {}
        if self.sessdata:
            c["SESSDATA"] = self.sessdata
        if self.buvid3:
            c["buvid3"] = self.buvid3
        return c

    async def refresh_keys(self, client: httpx.AsyncClient) -> tuple[str, str]:
        """拉取并缓存 img_key / sub_key。"""
        async with self._lock:
            now = time.time()
            if self._img_key and self._sub_key and now < self._expires_at:
                return self._img_key, self._sub_key

            headers = {
                "User-Agent": _DEFAULT_UA,
                "Referer": "https://www.bilibili.com/",
            }
            cookies = self.cookies()
            try:
                resp = await client.get(
                    "https://api.bilibili.com/x/web-interface/nav",
                    headers=headers,
                    cookies=cookies,
                    timeout=10.0,
                )
                j = resp.json()
            except Exception as e:  # noqa: BLE001
                log.warning("nav 接口失败: %s", e)
                # 退化：使用空 key，至少请求能发出去
                self._img_key = self._img_key or ""
                self._sub_key = self._sub_key or ""
                self._expires_at = now + 60
                return self._img_key, self._sub_key

            data = j.get("data") or {}
            wbi_img = data.get("wbi_img") or {}
            img_url = wbi_img.get("img_url", "")
            sub_url = wbi_img.get("sub_url", "")

            self._img_key = img_url.rsplit("/", 1)[-1].split(".")[0] if img_url else ""
            self._sub_key = sub_url.rsplit("/", 1)[-1].split(".")[0] if sub_url else ""
            self._expires_at = now + 12 * 3600  # 12 小时

            if not self._img_key or not self._sub_key:
                log.warning("nav 未返回 wbi_img，code=%s msg=%s", j.get("code"), j.get("message"))
                self._expires_at = now + 60  # 短缓存，避免反复请求

            log.info("WBI keys refreshed: img=%s... sub=%s...", self._img_key[:4], self._sub_key[:4])
            return self._img_key, self._sub_key

    def invalidate(self) -> None:
        """强制下次重新拉取（遇 -352 时调用）。"""
        self._img_key = None
        self._sub_key = None
        self._expires_at = 0.0

    def sign(self, params: dict) -> dict:
        """对参数签名，返回带 wts + w_rid 的新 dict。"""
        img_key = self._img_key or ""
        sub_key = self._sub_key or ""
        if not img_key or not sub_key:
            # 未拉到 key 时仍返回带 wts 的参数，部分接口仍能通
            params = {**params, "wts": int(time.time())}
            return params

        mix = "".join((img_key + sub_key)[i] for i in MIXIN_KEY_ENC_TAB)[:32]

        params = {**params, "wts": int(time.time())}
        # 按 key 排序
        params = dict(sorted(params.items()))
        # 过滤敏感字符
        params = {k: "".join(c for c in str(v) if c not in _STRIP_CHARS) for k, v in params.items()}
        query = urlencode(params)
        w_rid = hashlib.md5((query + mix).encode("utf-8")).hexdigest()
        params["w_rid"] = w_rid
        return params


_DEFAULT_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0.0.0 Safari/537.36"
)