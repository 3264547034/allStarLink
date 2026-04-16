"""AREDN 在线快照任务入口。"""

import asyncio
import json
import logging
import math
from datetime import datetime, timedelta
from uuid import uuid4

from ....app.context import AppContext
from ..models.domain import ArednRuntimeState
from ..schedules.online_snapshot_schedule import build_aredn_online_snapshot_schedule
from ..services.online_snapshot_service import ArednOnlineSnapshotService

logger = logging.getLogger(__name__)


class ArednOnlineSnapshotJob:
    """按整点执行 AREDN 聚合快照抓取与同步。"""

    name = "aredn.online_snapshot"

    def __init__(self, context: AppContext) -> None:
        self.context = context
        self.schedule_spec = build_aredn_online_snapshot_schedule(context.settings)
        self.service = ArednOnlineSnapshotService(context)
        self.state = ArednRuntimeState()
        self._running = False
        self.lock_key = "aredn:online_snapshot:run_lock"
        self.state_key = "aredn:online_snapshot:state"
        self.current_batch_key = "aredn:online_snapshot:current_batch"
        self.last_success_key = "aredn:online_snapshot:last_success_batch"
        self.last_failed_key = "aredn:online_snapshot:last_failed_batch"
        self.lock_ttl_seconds = max(int(self.schedule_spec.interval_seconds or 3600) * 2, 7200)
        self.resume_retry_seconds = 10
        self._startup_recovery_pending = True

    async def start(self) -> None:
        self._running = True
        logger.info("aredn.online_snapshot: 任务启动")

        try:
            while self._running:
                action = await self._decide_next_action()
                if action == "resume":
                    logger.info("aredn.online_snapshot: 检测到未完成批次，立即启动新批次重跑")
                elif action == "retry":
                    logger.info(
                        "aredn.online_snapshot: 检测到运行锁存在，%s 秒后重试恢复",
                        self.resume_retry_seconds,
                    )
                    await asyncio.sleep(self.resume_retry_seconds)
                    continue
                else:
                    await self._sleep_to_next_hour()

                if not self._running:
                    break
                executed = await self.run_once()
                self._startup_recovery_pending = False
                if not executed:
                    logger.info(
                        "aredn.online_snapshot: 运行锁仍存在，%s 秒后重试",
                        self.resume_retry_seconds,
                    )
                    await asyncio.sleep(self.resume_retry_seconds)
        except asyncio.CancelledError:
            logger.info("aredn.online_snapshot: 任务已取消")
            raise

    async def run_once(self) -> bool:
        lock_token = str(uuid4())
        lock_acquired = await self.context.redis_client.set(
            self.lock_key,
            lock_token,
            nx=True,
            ex=self.lock_ttl_seconds,
        )
        if not lock_acquired:
            logger.warning("aredn.online_snapshot: 运行锁已存在，跳过本轮执行")
            return False

        batch_no = await self.context.batch_manager.get_or_create_current_hour_batch_no()
        self.state.current_batch_no = batch_no
        self.state.lock_token = lock_token

        await self._write_state("running", batch_no)
        logger.info("aredn.online_snapshot: 已获取运行锁，开始执行 batch_no=%s", batch_no)

        try:
            await self.service.capture_and_sync(batch_no)
            await self.context.redis_client.set(self.last_success_key, batch_no)
            await self._write_state("success", batch_no)
            logger.info("aredn.online_snapshot: 本轮执行成功 batch_no=%s", batch_no)
        except Exception:
            await self.context.redis_client.set(self.last_failed_key, batch_no)
            await self._write_state("failed", batch_no)
            logger.exception("aredn.online_snapshot: 本轮执行失败 batch_no=%s", batch_no)
            raise
        finally:
            current_token = await self.context.redis_client.get(self.lock_key)
            if current_token == lock_token:
                await self.context.redis_client.delete(self.lock_key)
                logger.info("aredn.online_snapshot: 已释放运行锁 batch_no=%s", batch_no)
        return True

    async def shutdown(self) -> None:
        self._running = False
        await self.service.close()

    async def _decide_next_action(self) -> str:
        raw_state = await self.context.redis_client.get(self.state_key)
        if not raw_state:
            return "sleep"
        try:
            payload = json.loads(raw_state)
        except (TypeError, ValueError, json.JSONDecodeError):
            return "sleep"

        if payload.get("status") not in {"running", "failed"}:
            return "sleep"

        current_lock = await self.context.redis_client.get(self.lock_key)
        if current_lock and self._startup_recovery_pending:
            await self.context.redis_client.delete(self.lock_key)
            logger.warning("aredn.online_snapshot: 启动恢复检测到旧运行锁，已清理后准备重跑")
            return "resume"

        if current_lock:
            return "retry"

        return "resume"

    async def _sleep_to_next_hour(self) -> None:
        seconds = self._seconds_to_next_hour()
        next_run_time = datetime.now() + timedelta(seconds=seconds)
        logger.info(
            "aredn.online_snapshot: 下轮将在 %s 执行，等待 %s 秒",
            next_run_time.strftime("%Y-%m-%d %H:%M:%S"),
            seconds,
        )
        await asyncio.sleep(seconds)

    async def _write_state(self, status: str, batch_no: str) -> None:
        payload = json.dumps(
            {
                "status": status,
                "batch_no": batch_no,
                "updated_at": datetime.now().isoformat(),
            },
            ensure_ascii=True,
        )
        await self.context.redis_client.set(self.state_key, payload)
        await self.context.redis_client.set(self.current_batch_key, batch_no)

    @staticmethod
    def _seconds_to_next_hour() -> int:
        now = datetime.now()
        next_hour = now.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
        return max(1, math.ceil((next_hour - now).total_seconds()))
