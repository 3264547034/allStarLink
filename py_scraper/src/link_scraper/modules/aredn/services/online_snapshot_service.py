"""AREDN 在线快照服务。"""

import logging
from datetime import datetime

from ....app.context import AppContext
from ....sources import build_source_components
from ....utils import GeoEnricher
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
        self.geo_enricher = GeoEnricher(context.redis_client)

    async def capture_and_sync(self, batch_no: str) -> None:
        payload = await self.source_components.client.fetch_node_list()
        if not payload:
            logger.warning("aredn.online_snapshot: 本轮未拿到 out.json 数据")
            return

        captured_at = datetime.now()
        count = self.source_components.mapper.map_online_count(payload, captured_at=captured_at)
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
        await self.repository.persist_graph_snapshot(graph_nodes, graph_links)
        logger.info(
            "aredn.online_snapshot: 批次同步完成 batch_no=%s nodes=%s links=%s",
            batch_no,
            len(nodes),
            len(graph_links),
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
