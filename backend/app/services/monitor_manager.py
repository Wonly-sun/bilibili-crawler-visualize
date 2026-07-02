"""监控管理器：管理所有 MonitorTask 的生命周期。"""
from __future__ import annotations

import asyncio
import logging
from typing import Dict, List, Optional

from app.services.monitor_task import MonitorTask


log = logging.getLogger(__name__)


class MonitorManager:
    """全局单例。"""

    def __init__(self) -> None:
        self._tasks: Dict[str, MonitorTask] = {}
        self._lock = asyncio.Lock()

    async def start(self, bvid: str) -> MonitorTask:
        async with self._lock:
            task = self._tasks.get(bvid)
            if task and task._task is not None and not task._task.done():
                return task
            task = MonitorTask(bvid)
            self._tasks[bvid] = task
        await task.start()
        return task

    async def stop(self, bvid: str) -> bool:
        async with self._lock:
            task = self._tasks.get(bvid)
            if not task:
                return False
        await task.stop()
        async with self._lock:
            self._tasks.pop(bvid, None)
        return True

    def get(self, bvid: str) -> Optional[MonitorTask]:
        return self._tasks.get(bvid)

    def list_bvids(self) -> List[str]:
        return list(self._tasks.keys())

    def count(self) -> int:
        return len(self._tasks)


monitor_manager = MonitorManager()