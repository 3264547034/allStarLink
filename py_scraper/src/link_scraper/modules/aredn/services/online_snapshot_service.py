"""AREDN 在线快照服务。"""

import logging
from datetime import datetime

from ....app.context import AppContext
from ....sources import build_source_components
from ....utils import GeoEnricher
from ....utils.neo4j_topology_task_repository import Neo4jTopologyTaskRepository
from ....utils.neo4j_topology_write_lock import Neo4jTopologyWriteLock
from ..mappers import ArednRecordMapper
from ..models.domain import ArednNodeSnapshot
from ..repositories.online_snapshot_repository import ArednOnlineSnapshotRepository

logger = logging.getLogger(__name__)


class ArednOnlineSnapshotService:
    """执行 AREDN 单批快照抓取、清洗、增强与持久化。"""

    def __init__(self, context: AppContext) -> None:
        self.context = context
        self.source_components = build_source_components("aredn", context.settings)
        self.repository = ArednOnlineSnapshotRepository(
            context.relational_storage_manager,
            context.graph_storage_manager,
        )
        self.topology_task_repository = Neo4jTopologyTaskRepository(context.relational_storage_manager)
        self.write_lock = Neo4jTopologyWriteLock(context.redis_client)
        self.geo_enricher = GeoEnricher(context.redis_client)

    async def capture_and_sync(self, batch_no: str) -> None:
        payload = await self.source_components.client.fetch_node_list()
        if not payload:
            logger.warning("aredn.online_snapshot: 本轮未拿到 out.json 数据")
            return

        captured_at = datetime.now()
        count = self.source_components.mapper.map_online_count(payload, captured_at=captured_at, batch_no=batch_no)
        nodes = self.source_components.mapper.map_snapshot(payload, batch_no)
        logger.info(
            "aredn.online_snapshot: 开始处理批次 batch_no=%s online_count=%s",
            batch_no,
            count.count,
        )

        await self._enrich_nodes(nodes)

        detail_records = [ArednRecordMapper.map_detail(node) for node in nodes]
        dim_records = [ArednRecordMapper.map_dim_detail(node) for node in nodes]
        graph_nodes = [ArednRecordMapper.map_graph_node(node) for node in nodes]
        graph_links = ArednRecordMapper.map_graph_links(nodes)

        await self.repository.persist_mysql_snapshot(
            ArednRecordMapper.map_online_count(count),
            detail_records,
            dim_records,
        )

        # 2. MySQL 写入后的步骤：异常只记日志，不往上抛（核心数据已落库）
        try:
            if self.context.settings.enable_graph_sync:
                lock_token = await self.write_lock.acquire(f"{batch_no}:aredn:online_snapshot")
                try:
                    await self.repository.persist_graph_snapshot(graph_nodes, graph_links)
                    await self.topology_task_repository.mark_success(batch_no, "aredn", "online_snapshot")
                except Exception as exc:
                    await self.topology_task_repository.mark_failed(
                        batch_no,
                        "aredn",
                        "online_snapshot",
                        f"{type(exc).__name__}: {exc}",
                    )
                    logger.error("aredn.online_snapshot: Neo4j 拓扑构建失败 batch_no=%s error=%s", batch_no, exc, exc_info=True)
                finally:
                    await self.write_lock.release(lock_token)
            logger.info(
                "aredn.online_snapshot: 批次同步完成 batch_no=%s nodes=%s links=%s",
                batch_no,
                len(nodes),
                len(graph_links),
            )
        except Exception as exc:
            logger.error(
                "aredn.online_snapshot: MySQL 写入后处理异常 batch_no=%s error=%s",
                batch_no,
                exc,
                exc_info=True,
            )

    async def close(self) -> None:
        await self.source_components.client.close()

    async def _enrich_nodes(self, nodes: list[ArednNodeSnapshot]) -> None:
        candidates = [
            {"latitude": node.latitude, "longitude": node.longitude}
            for node in nodes
        ]
        enriched = await self.geo_enricher.enrich_nodes(candidates)

        success_count = 0
        for node, geo in zip(nodes, enriched):
            node.country = geo.get("geo_country_code", "")
            node.continent = geo.get("continent", "")
            node.city = geo.get("city", "")
            if node.country or node.continent or node.city:
                success_count += 1

        logger.info(
            "aredn.online_snapshot: 地理增强完成 total=%s success=%s",
            len(nodes),
            success_count,
        )
