"""封面下载服务。

下载到 data/covers/{bvid}.jpg，带 Referer 绕过 CDN 热链保护。
失败时返回 None，不影响主流程。
"""
from __future__ import annotations

import asyncio
import logging
from pathlib import Path
from typing import Optional

import aiofiles
import httpx

from app.config import settings


log = logging.getLogger(__name__)


_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0.0.0 Safari/537.36"
)


async def download_cover(bvid: str, url: str) -> Optional[str]:
    """下载封面到本地。返回相对路径或 None。"""
    if not url or not bvid:
        return None

    dest: Path = settings.resolved_cover_dir / f"{bvid}.jpg"
    # 已存在且有效则跳过
    if dest.exists() and dest.stat().st_size > 1024:
        return f"/static/covers/{bvid}.jpg"

    headers = {
        "User-Agent": _USER_AGENT,
        "Referer": "https://www.bilibili.com/",
        "Accept": "image/webp,image/apng,image/*,*/*;q=0.8",
    }

    last_err: Optional[str] = None
    for attempt in range(3):
        try:
            async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
                resp = await client.get(url, headers=headers)
                resp.raise_for_status()
                if len(resp.content) < 1024:
                    raise ValueError(f"too small: {len(resp.content)} bytes")
                async with aiofiles.open(dest, "wb") as f:
                    await f.write(resp.content)
                log.info("cover saved: %s (%d bytes)", dest.name, len(resp.content))
                return f"/static/covers/{bvid}.jpg"
        except Exception as e:  # noqa: BLE001
            last_err = f"{type(e).__name__}: {e}"
            await asyncio.sleep(0.5 * (attempt + 1))

    log.warning("cover download failed for %s: %s", bvid, last_err)
    # 清理空文件
    try:
        if dest.exists() and dest.stat().st_size < 1024:
            dest.unlink()
    except OSError:
        pass
    return None