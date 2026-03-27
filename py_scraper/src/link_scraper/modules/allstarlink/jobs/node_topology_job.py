"""AllStarLink `node_topology` 任务入口。"""

import asyncio
import logging
import math
from datetime import datetime, timedelta

from ....app.context import AppContext
from ..models.domain import NodeTopologyRuntimeState
from ..repositories import NodeListSnapshotRepository
from ..schedules.node_topology_schedule import build_node_topology_schedule
from ..services.node_topology_service import NodeTopologyRuntime, build_node_topology_runtime

logger = logging.getLogger(__name__)


class NodeTopologyJob:
    """提供给调度器执行的 `node_topology` 任务入口。"""

    name = "allstarlink.node_topology"

    def __init__(self, context: AppContext) -> None:
        self.context = context
        self.schedule_spec = build_node_topology_schedule(context.settings)
        self.runtime: NodeTopologyRuntime = build_node_topology_runtime(context)
        self.snapshot_repository = NodeListSnapshotRepository(
            context.redis_client,
            context.relational_storage_manager,
        )
        self.state = NodeTopologyRuntimeState()
        self._running = False

    async def start(self) -> None:
        """连续运行主链任务。"""

        self._running = True
        queue_size = await self.context.priority_queue.get_size()
        if queue_size == 0:
            await self.context.priority_queue.clear()

        self.state.current_batch_no = await self.context.batch_manager.get_or_create_current_hour_batch_no()
        if self.state.current_batch_no:
            self.runtime.worker.set_batch_no(self.state.current_batch_no)

        worker_task = asyncio.create_task(self.runtime.worker.start(), name=f"{self.name}.worker")
        try:
            while self._running:
                await self.run_once()
        except asyncio.CancelledError:
            logger.info("Node topology job cancelled")
            raise
        finally:
            worker_task.cancel()
            await asyncio.gather(worker_task, return_exceptions=True)

    async def run_once(self) -> None:
        """执行一轮主链状态判断。"""

        queue_size = await self.context.priority_queue.get_size()
        current_batch_no = await self.context.batch_manager.get_or_create_current_hour_batch_no()
        summary = await self.snapshot_repository.get_last_summary()
        if queue_size == 0:
            if summary and summary.batch_no == current_batch_no and summary.status == "success":
                logger.info(
                    "node_topology: 当前批次已完成且队列为空，跳过重跑 batch_no=%s",
                    current_batch_no,
                )
                await asyncio.sleep(self._calculate_seconds_to_next_hour())
                return

            if summary and summary.batch_no == current_batch_no and summary.status == "running":
                await self.snapshot_repository.update_status(current_batch_no, "success")
                logger.info(
                    "node_topology: 当前批次队列已清空，摘要状态更新为 success 并跳过重跑 batch_no=%s",
                    current_batch_no,
                )
                await asyncio.sleep(self._calculate_seconds_to_next_hour())
                return

            await self.context.priority_queue.clear()
            await self.runtime.scanner.scan_and_update()
            self.state.current_batch_no = self.runtime.scanner.get_current_batch_no()
            if self.state.current_batch_no:
                self.runtime.worker.set_batch_no(self.state.current_batch_no)

            # 计算到下一个整点的休眠时间
            sleep_seconds = self._calculate_seconds_to_next_hour()
            next_run_time = datetime.now() + timedelta(seconds=sleep_seconds)
            logger.info(
                "node_topology: 本轮扫描完成，将在 %s 秒后开始新一轮（下一个整点：%s）",
                sleep_seconds,
                next_run_time.strftime("%Y-%m-%d %H:%M:%S")
            )
            await asyncio.sleep(sleep_seconds)
            return

        await asyncio.sleep(10)

    def _calculate_seconds_to_next_hour(self) -> int:
        """计算当前时间到下一个整点小时的秒数。

        如果距离下一个整点少于 3 分钟，则跳到再下一个整点，避免过于频繁的扫描。
        """
        now = datetime.now()
        next_hour = now.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
        seconds = math.ceil((next_hour - now).total_seconds())

        # 如果距离下一个整点少于 3 分钟，跳到再下一个整点
        if seconds < 180:
            next_hour += timedelta(hours=1)
            seconds = math.ceil((next_hour - now).total_seconds())

        return seconds

    async def shutdown(self) -> None:
        self._running = False
        await self.runtime.close()
