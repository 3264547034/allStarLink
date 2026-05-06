"""AllStarLink `node_detail_backfill` 任务入口。"""

import logging

from ....app.context import AppContext
from ..schedules.node_detail_backfill_schedule import build_node_detail_backfill_schedule
from ..services.node_detail_backfill_service import NodeDetailBackfillService

logger = logging.getLogger(__name__)


class NodeDetailBackfillJob:
    """定时补全离线节点详情的常驻任务。"""

    name = "allstarlink.node_detail_backfill"

    def __init__(self, context: AppContext) -> None:
        self.schedule_spec = build_node_detail_backfill_schedule(context.settings)
        self.service = NodeDetailBackfillService(context)

    async def start(self) -> None:
        """启动任务主循环。"""

        logger.info("node_detail_backfill: job start")
        await self.service.run()

    async def run_once(self) -> None:
        """执行一次任务轮询。"""

        await self.service.run_once()

    async def shutdown(self) -> None:
        """关闭任务资源。"""

        logger.info("node_detail_backfill: job shutdown")
        await self.service.close()

