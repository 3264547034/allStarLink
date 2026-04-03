"""BrandMeister 通用 job 基类。"""

from __future__ import annotations

import asyncio
import logging
import math
from datetime import datetime, timedelta
from uuid import uuid4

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
        self.resume_retry_seconds = 10
        interval_seconds = int(self.schedule_spec.interval_seconds or 3600)
        self.lock_ttl_seconds = max(interval_seconds * 2, 7200)

    async def start(self) -> None:
        self._running = True
        while self._running:
            action = await self._decide_next_action()
            if action == "sleep":
                await asyncio.sleep(self._seconds_to_next_hour())
            else:
                executed = await self.run_once()
                if executed:
                    continue
                await asyncio.sleep(self.resume_retry_seconds)

            if not self._running:
                break

    async def run_once(self) -> bool:
        batch_no = await self.context.batch_manager.get_or_create_current_hour_batch_no()
        lock_token = str(uuid4())
        if not await self.redis_repository.acquire_lock(
            self.task_name,
            lock_token,
            self.lock_ttl_seconds,
        ):
            logger.info("%s: current batch is still locked, retry later", self.name)
            return False

        try:
            await self.redis_repository.set_task_status(self.task_name, batch_no, "RUNNING")
            await self.service.capture_and_sync(batch_no)
            await self.redis_repository.set_task_status(self.task_name, batch_no, "SUCCESS")
        except Exception as exc:
            await self.redis_repository.set_task_status(
                self.task_name,
                batch_no,
                "FAILED",
                last_error=str(exc),
            )
            raise
        finally:
            await self.redis_repository.release_lock(self.task_name, lock_token)
        return True

    async def shutdown(self) -> None:
        self._running = False
        await self.service.close()

    async def _decide_next_action(self) -> str:
        batch_no = await self.context.batch_manager.get_or_create_current_hour_batch_no()
        state = await self.redis_repository.get_task_status(self.task_name, batch_no)
        if state is None:
            logger.info("%s: current batch has no status, run immediately batch_no=%s", self.name, batch_no)
            return "resume"

        if state.status.upper() == "SUCCESS":
            logger.info("%s: current batch already completed, wait for next hour batch_no=%s", self.name, batch_no)
            return "sleep"

        logger.info(
            "%s: current batch status=%s, continue current hour execution batch_no=%s",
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
