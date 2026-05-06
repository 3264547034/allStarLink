"""BrandMeister 通用 job 基类。"""

from __future__ import annotations

import asyncio
import logging
import math
from datetime import datetime, timedelta

from ..repositories import BrandMeisterRedisRepository

logger = logging.getLogger(__name__)


class BrandMeisterBaseJob:
    """统一处理整点等待、运行锁和状态写入。"""

    name = ""
    task_name = ""

    def __init__(self, context, schedule_spec, service) -> None:
        self.context = context
        self.schedule_spec = schedule_spec
        self.service = service
        self.redis_repository = BrandMeisterRedisRepository(context.redis_client)
        self._running = False

    async def start(self) -> None:
        self._running = True
        logger.info("%s：任务启动", self.name)
        while self._running:
            action = await self._decide_next_action()
            if action == "sleep":
                await asyncio.sleep(self._seconds_to_next_hour())
            else:
                await self.run_once()
                continue

            if not self._running:
                break

    async def run_once(self) -> bool:
        batch_no = await self.context.batch_manager.get_or_create_current_hour_batch_no()

        try:
            logger.info("%s：开始执行当前批次，batch_no=%s", self.name, batch_no)
            await self.redis_repository.set_task_status(self.task_name, batch_no, "RUNNING")
            await self.service.capture_and_sync(batch_no)
            await self.redis_repository.set_task_status(self.task_name, batch_no, "SUCCESS")
            await self._sync_graph_if_ready(batch_no)
            logger.info("%s：当前批次执行完成，batch_no=%s", self.name, batch_no)
        except Exception as exc:
            await self.redis_repository.set_task_status(
                self.task_name,
                batch_no,
                "FAILED",
                last_error=str(exc),
            )
            logger.error("%s：当前批次执行失败，batch_no=%s，错误原因=%s", self.name, batch_no, exc, exc_info=True)
            raise
        return True

    async def shutdown(self) -> None:
        self._running = False
        await self.service.close()
        logger.info("%s：任务停止", self.name)

    async def _sync_graph_if_ready(self, batch_no: str) -> None:
        if not self.context.settings.enable_graph_sync:
            return

        from ..services.graph_sync_service import BrandMeisterGraphSyncService

        await BrandMeisterGraphSyncService(self.context).sync_if_ready(batch_no, self.task_name)

    async def _decide_next_action(self) -> str:
        batch_no = await self.context.batch_manager.get_or_create_current_hour_batch_no()
        state = await self.redis_repository.get_task_status(self.task_name, batch_no)
        if state is None:
            logger.info("%s：当前批次暂无状态，立即执行，batch_no=%s", self.name, batch_no)
            return "resume"

        if state.status.upper() == "SUCCESS":
            logger.info("%s：当前批次已完成，等待下一小时批次，batch_no=%s", self.name, batch_no)
            return "sleep"

        logger.info(
            "%s：当前批次状态=%s，继续执行本小时批次，batch_no=%s",
            self.name,
            state.status,
            batch_no,
        )
        return "resume"

    @staticmethod
    def _seconds_to_next_hour() -> int:
        now = datetime.now()
        next_hour = now.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
        return max(1, math.ceil((next_hour - now).total_seconds()))
