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
            clickhouse_manager=context.clickhouse_storage_manager,
        )
        self.state = NodeTopologyRuntimeState()
        self._running = False

    async def start(self) -> None:
        """连续运行拓扑 worker，并跟踪当前批次状态。"""

        self._running = True
        await self._sync_worker_batch_from_summary()

        # 1. 启动多个并发 worker，共享限流器和同一个节点详情队列。
        # 2. 每个 worker 独立消费节点详情，但总请求速率仍由共享 limiter 控制。
        # 3. 退出时统一取消所有 worker，避免残留后台任务。
        worker_tasks = [
            asyncio.create_task(worker.start(), name=f"{self.name}.worker.{index + 1}")
            for index, worker in enumerate(self.runtime.workers)
        ]
        try:
            while self._running:
                await self.run_once()
        except asyncio.CancelledError:
            logger.info("Node topology job cancelled")
            raise
        finally:
            for worker_task in worker_tasks:
                worker_task.cancel()
            await asyncio.gather(*worker_tasks, return_exceptions=True)

    async def run_once(self) -> None:
        """同步 worker 批次，并在空闲时等待下一轮小时快照。"""

        queue_size = await self.context.priority_queue.get_size()
        summary = await self.snapshot_repository.get_last_summary()
        await self._sync_worker_batch_from_summary(summary)

        if queue_size == 0:
            if (
                summary
                and summary.batch_no == self.state.current_batch_no
                and summary.status == "success"
            ):
                wait_seconds = self._calculate_seconds_to_next_hour()
                logger.info(
                    "node_topology: 当前批次已完成且队列为空，等待下一小时快照 batch_no=%s",
                    self.state.current_batch_no,
                )
                await asyncio.sleep(wait_seconds)
                return

            await asyncio.sleep(10)
            return

        await asyncio.sleep(10)

    async def _sync_worker_batch_from_summary(self, summary=None) -> None:
        summary = summary or await self.snapshot_repository.get_last_summary()
        if not summary or summary.status != "running" or not summary.batch_no:
            return

        if summary.batch_no != self.state.current_batch_no:
            self.state.current_batch_no = summary.batch_no
            # 1. 批次切换时，将最新 batch_no 同步到所有并发 worker。
            # 2. 所有 worker 必须使用同一个批次号，避免写入批次不一致。
            # 3. 统一同步后再继续消费当前小时队列。
            for worker in self.runtime.workers:
                worker.set_batch_no(summary.batch_no)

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
