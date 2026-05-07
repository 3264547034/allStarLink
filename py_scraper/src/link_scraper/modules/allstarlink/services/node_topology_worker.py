"""`node_topology` 任务的队列消费 worker。"""

import asyncio
import logging
import random
import time
from contextlib import asynccontextmanager
from typing import Any, Dict, Optional

from ....config.settings import NetworkRuntimeConfig
from ....task_queue.priority_queue import RedisPriorityQueue
from ....utils.rate_limiter import RateLimiter
from ..models.payload import AslNodeDetailsPayload
from ..repositories.node_topology_repository import NodeTopologyRepositories
from .node_topology_fetch_service import NodeTopologyFetchService
from .node_topology_parse_service import NodeTopologyParseService

logger = logging.getLogger(__name__)


class NodeTopologyRequestCoordinator:
    """统一控制节点详情请求的并发数与启动节奏。"""

    def __init__(
        self,
        rate_limiter: RateLimiter,
        network_config: NetworkRuntimeConfig,
        max_inflight_requests: int,
    ) -> None:
        self.rate_limiter = rate_limiter
        self.network_config = network_config
        self.semaphore = asyncio.Semaphore(max_inflight_requests)
        self._start_lock = asyncio.Lock()
        self._next_start_at = 0.0

    @asynccontextmanager
    async def request_slot(self, worker_name: str, node_id: int):
        """按共享节奏发放请求槽位，确保启动时刻错峰。"""

        await self.semaphore.acquire()
        try:
            # 1. 先占用一个并发槽位，限制同时在飞的请求数。
            # 2. 再等待共享节拍器放行，保证请求启动时刻按 0.3-0.5 秒错开。
            # 3. 最后叠加共享限流器校验，确保总请求数不超过全局上限。
            await self._wait_for_turn(worker_name, node_id)
            yield
        finally:
            self.semaphore.release()

    async def _wait_for_turn(self, worker_name: str, node_id: int) -> None:
        while True:
            wait_seconds = 0.0
            async with self._start_lock:
                now = time.monotonic()
                wait_seconds = max(0.0, self._next_start_at - now)
                if wait_seconds > 0:
                    pass
                elif not await self.rate_limiter.can_make_request():
                    wait_seconds = max(self.rate_limiter.get_remaining_time(), 0.1)
                    logger.debug(
                        "node_topology: %s 请求节点 %s 时命中共享限流器，%.2f 秒后重试",
                        worker_name,
                        node_id,
                        wait_seconds,
                    )
                else:
                    interval_seconds = random.uniform(
                        self.network_config.request_delay_min,
                        self.network_config.request_delay_max,
                    )
                    self._next_start_at = now + interval_seconds
                    logger.debug(
                        "node_topology: %s 获取节点 %s 请求许可成功，下次最早启动间隔=%.2f秒",
                        worker_name,
                        node_id,
                        interval_seconds,
                    )
                    return

            await asyncio.sleep(wait_seconds or 0.1)


class NodeTopologyWorker:
    """负责消费节点详情队列并更新存储。"""

    def __init__(
        self,
        redis_queue: RedisPriorityQueue,
        network_config: NetworkRuntimeConfig,
        rate_limiter: RateLimiter,
        fetch_service: NodeTopologyFetchService,
        parse_service: NodeTopologyParseService,
        sync_service,
        ods_service,
        repositories: NodeTopologyRepositories,
        snapshot_repository=None,
        graph_sync_service=None,
        worker_name: str = "worker-1",
        request_coordinator: NodeTopologyRequestCoordinator | None = None,
        batch_manager=None,
    ) -> None:
        self.redis_queue = redis_queue
        self.network_config = network_config
        self.rate_limiter = rate_limiter
        self.fetch_service = fetch_service
        self.parse_service = parse_service
        self.sync_service = sync_service
        self.ods_service = ods_service
        self.repositories = repositories
        self.snapshot_repository = snapshot_repository
        self.graph_sync_service = graph_sync_service
        self.worker_name = worker_name
        self.request_coordinator = request_coordinator
        self.batch_manager = batch_manager
        self.current_batch_no: Optional[str] = None
        self._success_marked_batch_no: Optional[str] = None

    def set_batch_no(self, batch_no: str) -> None:
        self.current_batch_no = batch_no
        if self._success_marked_batch_no != batch_no:
            self._success_marked_batch_no = None
        logger.info("node_topology: %s 当前批次号设为 %s", self.worker_name, batch_no)

    async def start(self) -> None:
        logger.info("node_topology: %s 启动", self.worker_name)
        while True:
            try:
                await self.process_queue()
                await asyncio.sleep(1)
            except Exception as exc:
                logger.error("node_topology: %s 运行异常: %s", self.worker_name, exc, exc_info=True)
                await asyncio.sleep(10)

    async def process_queue(self) -> None:
        await self._sync_batch_no_from_summary()

        node_id = await self.redis_queue.dequeue()
        if not node_id:
            await self._maybe_mark_current_batch_success()
            return

        queue_size = await self.redis_queue.get_size()
        logger.info(
            "node_topology: %s 取出节点详情任务，node_id=%s，剩余队列=%s",
            self.worker_name,
            node_id,
            queue_size,
        )

        try:
            # 1. 请求启动时刻由共享协调器统一调度，避免多个 worker 同时抢发请求。
            # 2. 协调器保证最多 3 个请求并发在飞，并按 0.3-0.5 秒节奏错峰启动。
            # 3. 请求完成后立即释放请求槽位，后续数据库写入不占用请求并发。
            if self.request_coordinator is not None:
                async with self.request_coordinator.request_slot(self.worker_name, int(node_id)):
                    node_data = await self.fetch_service.fetch_node_detail(node_id)
            else:
                node_data = await self.fetch_service.fetch_node_detail(node_id)
            if not node_data:
                logger.info("node_topology: %s 节点详情为空，node_id=%s", self.worker_name, node_id)
                return
            await self._update_databases(node_data)
            logger.info("node_topology: %s 节点详情处理完成，node_id=%s", self.worker_name, node_id)
        except Exception as exc:
            logger.error(
                "node_topology: %s 处理节点 %s 失败 - %s",
                self.worker_name,
                node_id,
                exc,
                exc_info=True,
            )

    async def _update_databases(self, data: Dict[str, Any] | AslNodeDetailsPayload) -> None:
        stats = self._get_stats(data)
        if not stats:
            await self._delete_offline_node(data)
            return

        # 1. 确保 batch_no 已同步，避免写入 NULL
        if not self.current_batch_no:
            await self._sync_batch_no_from_summary()
            if not self.current_batch_no:
                node_id = self._get_node_id(data)
                logger.warning(
                    "node_topology: %s 当前批次号为空，跳过节点详情处理 node_id=%s",
                    self.worker_name,
                    node_id,
                )
                return

        # 2. 解析节点详情并写入数据库
        bundle = await self.parse_service.parse_node_detail(data, self.current_batch_no)
        if not bundle:
            return

        await self.sync_service.sync_bundle(bundle)
        await self.ods_service.write_bundle(bundle)

    async def _delete_offline_node(self, data: Dict[str, Any] | AslNodeDetailsPayload) -> None:
        node_id = self._get_node_id(data)
        if not node_id:
            return

        deleted = await self.repositories.delete_offline_node(node_id, self.current_batch_no)
        if deleted:
            logger.info("node_topology: 已删除离线节点 %s", node_id)

    async def _maybe_mark_current_batch_success(self) -> None:
        if (
            not self.snapshot_repository
            or not self.current_batch_no
            or self._success_marked_batch_no == self.current_batch_no
        ):
            return

        if await self.redis_queue.is_batch_locked():
            return

        queue_size = await self.redis_queue.get_size()
        if queue_size != 0:
            return

        summary = await self.snapshot_repository.get_last_summary()
        if not summary or summary.batch_no != self.current_batch_no:
            return

        if summary.status == "success":
            self._success_marked_batch_no = self.current_batch_no
            return

        if summary.status == "running":
            await self.repositories.flush_ods()
            if self.graph_sync_service is not None:
                await self.graph_sync_service.sync_batch(self.current_batch_no)
            await self.snapshot_repository.update_status(self.current_batch_no, "success")
            self._success_marked_batch_no = self.current_batch_no
            logger.info("node_topology: 当前批次已全部完成，摘要状态更新为 success batch_no=%s", self.current_batch_no)

    async def _sync_batch_no_from_summary(self) -> None:
        """从快照摘要同步批次号，失败时回退到 BatchManager。

        同步策略：
            1. 优先从快照摘要（Redis key: allstarlink:node_list_snapshot:last_summary）读取
            2. 如果快照摘要不可用，回退到 BatchManager 获取当前小时批次号
            3. 确保 worker 始终有有效的批次号可用
        """
        # 1. 尝试从快照摘要获取批次号
        if self.snapshot_repository:
            summary = await self.snapshot_repository.get_last_summary()
            if summary and summary.status == "running" and summary.batch_no:
                if summary.batch_no != self.current_batch_no:
                    self.set_batch_no(summary.batch_no)
                    logger.info(
                        "node_topology: %s 从快照摘要同步批次号成功 batch_no=%s",
                        self.worker_name,
                        summary.batch_no,
                    )
                return

        # 2. 回退到 BatchManager 获取当前小时批次号
        if self.batch_manager and not self.current_batch_no:
            try:
                batch_no = await self.batch_manager.get_or_create_current_hour_batch_no()
                if batch_no:
                    self.set_batch_no(batch_no)
                    logger.info(
                        "node_topology: %s 从 BatchManager 获取批次号成功 batch_no=%s",
                        self.worker_name,
                        batch_no,
                    )
            except Exception as exc:
                logger.error(
                    "node_topology: %s 从 BatchManager 获取批次号失败: %s",
                    self.worker_name,
                    exc,
                    exc_info=True,
                )

    @staticmethod
    def _get_stats(data: Dict[str, Any] | AslNodeDetailsPayload) -> Dict[str, Any]:
        if isinstance(data, AslNodeDetailsPayload):
            return data.stats
        return data.get("stats", {})

    @staticmethod
    def _get_node_id(data: Dict[str, Any] | AslNodeDetailsPayload) -> str:
        if isinstance(data, AslNodeDetailsPayload):
            node_id_value = data.user_node.get("name", "")
        else:
            node_id_value = data.get("node_id", "")
            if not node_id_value:
                stats = data.get("stats", {})
                user_node = stats.get("user_node", {}) if isinstance(stats, dict) else {}
                node_id_value = user_node.get("name", "")

        return str(node_id_value) if node_id_value else ""
