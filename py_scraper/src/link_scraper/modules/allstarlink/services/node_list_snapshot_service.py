"""节点列表快照任务服务。"""

import logging
from datetime import datetime

from ....app.context import AppContext
from ....sources import build_source_components
from ....utils import GeoEnricher
from ..models.domain import NodeListSnapshot, NodeOnlineListItem
from ..repositories.node_list_snapshot_repository import NodeListSnapshotRepository

logger = logging.getLogger(__name__)


class NodeListSnapshotService:
    """抓取节点列表，并写入 Redis 最新摘要。"""

    def __init__(self, context: AppContext) -> None:
        self.context = context
        self.source_components = build_source_components(
            "allstarlink",
            context.settings,
        )
        self.repository = NodeListSnapshotRepository(
            context.redis_client,
            context.relational_storage_manager,
        )
        self.geo_enricher = GeoEnricher(context.redis_client)

    async def capture_snapshot(self) -> NodeListSnapshot | None:
        payload = await self.source_components.client.fetch_node_list()
        if not payload:
            logger.warning("Node list snapshot task received empty payload")
            return None

        nodes = self.source_components.mapper.map_node_list(payload)
        map_payload = await self.source_components.client.fetch_node_online_map()
        if map_payload:
            node_map = self.source_components.mapper.map_node_online_map(map_payload)
            nodes = self.source_components.mapper.attach_online_map(nodes, node_map)
            geo_candidate_count = len(
                [node for node in nodes if node.get("latitude") is not None and node.get("longitude") is not None]
            )
            logger.info("node_list_snapshot: 开始地理增强，可增强节点数=%s", geo_candidate_count)
            try:
                nodes = await self.geo_enricher.enrich_nodes(nodes)
            except Exception as exc:
                logger.error("node_list_snapshot: 地理增强失败，跳过本轮地理字段更新: %s", exc, exc_info=True)
            else:
                geo_success_count = len([node for node in nodes if node.get("geo_country_code")])
                logger.info("node_list_snapshot: 地理增强完成，成功补全节点数=%s", geo_success_count)

        batch_no = await self.context.batch_manager.get_or_create_current_hour_batch_no()
        items = [
            NodeOnlineListItem(
                node_id=node["node_id"],
                batch_no=batch_no,
                callsign=node.get("callsign", ""),
                frequency=node.get("frequency", ""),
                tone=node.get("tone", ""),
                location=node.get("location", ""),
                country=node.get("country", ""),
                site_name=node.get("site_name", ""),
                affiliation=node.get("affiliation", ""),
                connections=node.get("connections", 0),
                latitude=node.get("latitude"),
                longitude=node.get("longitude"),
                geo_country_code=node.get("geo_country_code", ""),
                continent=node.get("continent", ""),
                city=node.get("city", ""),
            )
            for node in nodes
        ]
        snapshot = NodeListSnapshot(
            source_name="allstarlink",
            batch_no=batch_no,
            status="running",
            captured_at=datetime.now(),
            node_count=len(nodes),
            connected_node_count=len([node for node in nodes if node.get("link_count", 0) > 0]),
        )
        await self.repository.save(snapshot)

        if items:
            await self.repository.insert_online_list(items)
            await self.repository.update_dim_nodes_geo(items)

        logger.info(
            "Captured node list snapshot: source=%s batch_no=%s status=%s node_count=%s connected_nodes=%s",
            snapshot.source_name,
            snapshot.batch_no,
            snapshot.status,
            snapshot.node_count,
            snapshot.connected_node_count,
        )
        return snapshot

    async def close(self) -> None:
        await self.source_components.client.close()
