"""`node_detail_backfill` 任务服务。"""

import asyncio
import logging
from dataclasses import dataclass
from datetime import datetime, timedelta

from ....app.context import AppContext
from ....task_queue import RedisFifoQueue
from ....sources import build_source_components
from ....utils import GeoEnricher
from ..repositories.node_detail_backfill_repository import (
    NodeDetailBackfillRepository,
    NodeDetailBackfillSummary,
)
from ..source.exceptions import NodeForbiddenException, NodeNotFoundException

logger = logging.getLogger(__name__)


@dataclass
class NodeDetailBackfillRoundState:
    """当前轮次的内存态统计。"""

    started_at: datetime
    total_nodes: int
    success_count: int = 0
    failed_count: int = 0


class NodeDetailBackfillService:
    """负责离线 ASL 节点详情补全。"""

    QUEUE_NAME = "allstarlink.node_detail_backfill"

    def __init__(self, context: AppContext) -> None:
        self.context = context
        self.task_config = context.settings.allstarlink.tasks.node_detail_backfill
        self.source_components = build_source_components("allstarlink", context.settings)
        self.repository = NodeDetailBackfillRepository(
            context.redis_client,
            context.relational_storage_manager,
        )
        self.queue = RedisFifoQueue(context.redis_client, self.QUEUE_NAME)
        self._round_state: NodeDetailBackfillRoundState | None = None

        self.geo_enricher = GeoEnricher(context.redis_client)

    async def run(self) -> None:
        """常驻运行节点详情补全任务。"""

        logger.info("node_detail_backfill: 任务开始运行")
        while True:
            # 1. 队列有积压时优先续跑，避免进程重启后重复扫描数据库。
            # 2. 队列为空时只读取一次 next_start_at，然后在本地定时等待。
            # 3. 到点后重新扫描过期节点并启动新一轮消费。
            queue_size = await self.queue.get_size()
            if queue_size > 0:
                await self._consume_until_empty()
                continue

            next_start_at = await self.repository.get_next_start_at()
            wait_seconds = self._calculate_wait_seconds(next_start_at)
            if wait_seconds > 0:
                logger.info(
                    "node_detail_backfill: 等待下次启动 next_start_at=%s wait_seconds=%s",
                    next_start_at.isoformat() if next_start_at else "",
                    wait_seconds,
                )
                await asyncio.sleep(wait_seconds)
                continue

            await self._start_new_round()

    async def run_once(self) -> None:
        """执行一次轮询动作，便于测试和手动调试。"""

        queue_size = await self.queue.get_size()
        if queue_size > 0:
            await self._consume_one_node()
            return

        await self._start_new_round()

    async def close(self) -> None:
        """关闭底层资源。"""

        logger.info("node_detail_backfill: 任务结束，开始释放资源")
        await self.source_components.client.close()
        logger.info("node_detail_backfill: 任务资源释放完成")

    async def _start_new_round(self) -> None:
        """启动新一轮补全任务。"""

        # 1. 查询超过 24 小时未更新的节点。
        # 2. 批量写入独立 FIFO 队列，保证失败节点可以回到队尾。
        # 3. 队列初始化完成后立即进入消费阶段。
        stale_node_ids = await self.repository.list_stale_node_ids(self.task_config.stale_after_hours)
        round_started_at = datetime.now()
        self._round_state = NodeDetailBackfillRoundState(
            started_at=round_started_at,
            total_nodes=len(stale_node_ids),
        )

        logger.info(
            "node_detail_backfill: 开始新一轮补全 stale_after_hours=%s total_nodes=%s",
            self.task_config.stale_after_hours,
            len(stale_node_ids),
        )

        if not stale_node_ids:
            await self._finish_current_round()
            return

        await self.queue.clear()
        added_count = await self.queue.batch_enqueue(stale_node_ids)
        logger.info(
            "node_detail_backfill: 新一轮队列装载完成 loaded_nodes=%s",
            added_count,
        )
        await self._consume_until_empty()

    async def _consume_until_empty(self) -> None:
        """持续消费直到当前队列为空。"""

        while True:
            queue_size = await self.queue.get_size()
            if queue_size == 0:
                await self._finish_current_round()
                return

            await self._consume_one_node()
            await asyncio.sleep(self.task_config.consume_interval_seconds)

    async def _consume_one_node(self) -> None:
        """消费一个节点。"""

        node_id = await self.queue.dequeue()
        if node_id is None:
            return

        logger.info("node_detail_backfill: 开始消费节点 node_id=%s", node_id)

        try:
            # 1. 复用现有 ASL client，请求节点详情接口。
            # 2. 只映射并更新主节点 DIM，不触发拓扑、ODS 或图数据逻辑。
            # 3. 请求成功后累计成功计数，用于轮次结束日志和摘要。
            payload = await self.source_components.client.fetch_node_detail(node_id)
            if not payload:
                raise ValueError("empty node detail payload")

            bundle = self.source_components.mapper.map_node_detail(payload)
            if not bundle:
                raise ValueError("node detail payload parse failed")


            if bundle.primary_node:
                await self._enrich_node(bundle.primary_node)

            await self.repository.update_primary_node(bundle)
            if self._round_state is not None:
                self._round_state.success_count += 1
            logger.info("node_detail_backfill: 节点消费成功 node_id=%s", node_id)

        # 1. 捕获 404/403 异常，直接丢弃节点，不重新入队
        except (NodeNotFoundException, NodeForbiddenException) as exc:
            if self._round_state is not None:
                self._round_state.failed_count += 1
            logger.warning(
                "node_detail_backfill: 节点不存在或禁止访问，已丢弃 node_id=%s error=%s",
                node_id,
                exc,
            )
            # 不重新入队，直接丢弃

        # 2. 其他异常重新放回队尾，避免节点丢失
        except Exception as exc:
            # 失败节点重新放回队尾，避免节点丢失。
            # 命中 429 时，client 内部会按现有 ASL 机制冷却 30 秒后返回。
            requeued = await self.queue.requeue_to_tail(node_id)
            if self._round_state is not None:
                self._round_state.failed_count += 1
            logger.error(
                "node_detail_backfill: 节点消费失败 node_id=%s requeued=%s error=%s",
                node_id,
                requeued,
                exc,
                exc_info=True,
            )

    async def _finish_current_round(self) -> None:
        """结束当前轮次并写入下一轮时间。"""

        # 1. 当前轮次结束后统一把下次启动时间推迟 24 小时。
        # 2. 同时保存最近一轮的摘要，便于后续排查任务完成情况。
        # 3. 最后清理内存态，避免影响下一轮统计。
        finished_at = datetime.now()
        next_start_at = finished_at + timedelta(hours=self.task_config.reschedule_after_hours)
        await self.repository.set_next_start_at(next_start_at)

        if self._round_state is None:
            self._round_state = NodeDetailBackfillRoundState(
                started_at=finished_at,
                total_nodes=0,
            )

        await self.repository.save_last_summary(
            NodeDetailBackfillSummary(
                started_at=self._round_state.started_at,
                finished_at=finished_at,
                total_nodes=self._round_state.total_nodes,
                success_count=self._round_state.success_count,
                failed_count=self._round_state.failed_count,
            )
        )
        logger.info(
            "node_detail_backfill: 当前轮次结束 total_nodes=%s success_count=%s failed_count=%s next_start_at=%s",
            self._round_state.total_nodes,
            self._round_state.success_count,
            self._round_state.failed_count,
            next_start_at.isoformat(),
        )
        self._round_state = None

    @staticmethod
    def _calculate_wait_seconds(next_start_at: datetime | None) -> int:
        """计算距离下一轮启动还需等待的秒数。"""

        if next_start_at is None:
            return 0

        wait_seconds = int((next_start_at - datetime.now()).total_seconds())
        return max(wait_seconds, 0)

    async def _enrich_node(self, node) -> None:
        """对单个节点进行地理增强。"""
        if not node.lat or not node.lon:
            return

        candidates = [{"latitude": node.lat, "longitude": node.lon}]
        try:
            enriched = await self.geo_enricher.enrich_nodes(candidates)
            if enriched:
                geo = enriched[0]
                node.country = geo.get("geo_country_code", "") or node.country
                node.continent = geo.get("continent", "") or node.continent
                node.city = geo.get("city", "") or node.city
                logger.debug(
                    "node_detail_backfill: 节点地理增强完成 node_id=%s country=%s continent=%s city=%s",
                    node.node_id,
                    node.country,
                    node.continent,
                    node.city,
                )
        except Exception as exc:
            logger.warning(
                "node_detail_backfill: 节点地理增强失败 node_id=%s error=%s",
                node.node_id,
                exc,
            )

