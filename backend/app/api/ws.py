"""WebSocket 端点：/ws/monitor/{bvid}

- 客户端 connect 即订阅
- 客户端发 {"type":"ping"} → 服务端回 {"type":"pong"}
- 客户端发 {"type":"leave"} → 服务端关连接
- 后端 monitor_task 通过 broadcaster 推送 snapshot / danmaku / comment / health
"""
from __future__ import annotations

import asyncio
import json
import logging
import time
from typing import Optional

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.core.broadcaster import broadcaster


log = logging.getLogger(__name__)

router = APIRouter()


async def _serve(ws: WebSocket, bvid: str, client_id: str) -> None:
    sub = await broadcaster.subscribe(bvid, client_id)
    await ws.send_text(json.dumps({
        "type": "hello",
        "ts": int(time.time() * 1000),
        "payload": {"bvid": bvid, "client_id": client_id, "queue_size": 64},
    }))
    log.info("WS connected: %s on %s", client_id, bvid)

    async def pump_out() -> None:
        """从订阅队列读消息并发送。"""
        try:
            while True:
                msg = await sub.queue.get()
                try:
                    await ws.send_text(json.dumps(msg, ensure_ascii=False))
                except Exception:  # noqa: BLE001
                    break
        except asyncio.CancelledError:
            raise

    pump_task = asyncio.create_task(pump_out())

    try:
        while True:
            text = await ws.receive_text()
            try:
                data = json.loads(text)
            except json.JSONDecodeError:
                continue
            t = data.get("type")
            if t == "ping":
                await ws.send_text(json.dumps({
                    "type": "pong", "ts": int(time.time() * 1000), "payload": {}
                }))
            elif t == "leave":
                break
    except WebSocketDisconnect:
        pass
    except Exception as e:  # noqa: BLE001
        log.warning("WS %s error: %s", client_id, e)
    finally:
        pump_task.cancel()
        try:
            await pump_task
        except (asyncio.CancelledError, Exception):  # noqa: BLE001
            pass
        await broadcaster.unsubscribe(bvid, sub)
        log.info("WS disconnected: %s on %s", client_id, bvid)


@router.websocket("/ws/monitor/{bvid}")
async def ws_monitor(ws: WebSocket, bvid: str) -> None:
    await ws.accept()
    bvid = bvid.strip()
    client_id = f"c{int(time.time() * 1000) % 1_000_000}"
    await _serve(ws, bvid, client_id)