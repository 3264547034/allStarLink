"""AllStarLink `node_online_count` 任务入口。"""

import asyncio
import math
from datetime import datetime, timedelta

from ....app.context import AppContext
from ..schedules.node_online_count_schedule import build_node_online_count_schedule
from ..services.node_online_count_service import NodeOnlineCountService


class NodeOnlineCountJob:
    """每小时整点统计一次当前在线节点总数。"""

    name = "allstarlink.node_online_count"

    def __init__(self, context: AppContext) -> None:
        self.schedule_spec = build_node_online_count_schedule(context.settings)
        self.service = NodeOnlineCountService(context)
        self._running = False

    async def start(self) -> None:
        self._running = True
        while self._running:
            await self.run_once()
            await asyncio.sleep(self._calculate_seconds_to_next_hour())

    async def run_once(self) -> None:
        await self.service.scan_current_hour_if_needed()

    def _calculate_seconds_to_next_hour(self) -> int:
        """计算从当前时刻到下一个整点的秒数。"""
        now = datetime.now()
        next_hour = now.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
        return max(1, math.ceil((next_hour - now).total_seconds()))

    async def shutdown(self) -> None:
        self._running = False
        await self.service.close()
