"""AllStarLink `node_list_snapshot` 任务入口。"""

import asyncio
import math
from datetime import datetime, timedelta

from ....app.context import AppContext
from ..schedules.node_list_snapshot_schedule import build_node_list_snapshot_schedule
from ..services.node_list_snapshot_service import NodeListSnapshotService


class NodeListSnapshotJob:
    """提供给调度器执行的节点列表快照任务入口。"""

    name = "allstarlink.node_list_snapshot"

    def __init__(self, context: AppContext) -> None:
        self.schedule_spec = build_node_list_snapshot_schedule(context.settings)
        self.service = NodeListSnapshotService(context)
        self._running = False

    async def start(self) -> None:
        self._running = True
        while self._running:
            await asyncio.sleep(self._calculate_seconds_to_next_hour())
            if not self._running:
                break
            await self.run_once()

    async def run_once(self) -> None:
        await self.service.capture_snapshot()

    def _calculate_seconds_to_next_hour(self) -> int:
        """计算从当前时刻到下一个整点的秒数。"""
        now = datetime.now()
        next_hour = now.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
        return max(1, math.ceil((next_hour - now).total_seconds()))

    async def shutdown(self) -> None:
        self._running = False
        await self.service.close()
