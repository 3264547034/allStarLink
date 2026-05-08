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

    BATCH_SIZE = 500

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

        await self._batch_update_link_status(nodes)
        await self._mark_offline_nodes(nodes)
        await self._refresh_topology_queue(nodes)

        if items:
            await self.repository.insert_online_list(items)
            geo_changed_items = await self._filter_geo_changed_items(items)
            if geo_changed_items:
                await self.repository.update_dim_nodes_geo(geo_changed_items)
            else:
                logger.info("node_list_snapshot: 本轮无地理字段变化，跳过 dim_asl_node_detail geo 更新")

        logger.info(
            "Captured node list snapshot: source=%s batch_no=%s status=%s node_count=%s connected_nodes=%s",
            snapshot.source_name,
            snapshot.batch_no,
            snapshot.status,
            snapshot.node_count,
            snapshot.connected_node_count,
        )
        return snapshot

    async def _batch_update_link_status(self, nodes: list[dict]) -> None:
        """批量更新 dim_asl_node_detail 的连接数、最后在线时间和活跃状态。

        对于新节点，会插入 online_list 中的完整基本信息（callsign, site_name 等）。
        对于已存在节点，只更新连接状态字段，避免覆盖 detail 接口的完整数据。
        """
        if not nodes:
            return

        # 1. 构建 NodeOnlineListItem 对象（复用已有的构建逻辑）
        batch_no = await self.context.batch_manager.get_or_create_current_hour_batch_no()
        now = datetime.now()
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
                connections=node.get("link_count", 0),
                latitude=node.get("latitude"),
                longitude=node.get("longitude"),
                geo_country_code=node.get("geo_country_code", ""),
                continent=node.get("continent", ""),
                city=node.get("city", ""),
            )
            for node in nodes
        ]

        # 2. 批量 upsert
        total_batches = (len(items) + self.BATCH_SIZE - 1) // self.BATCH_SIZE
        for index in range(0, len(items), self.BATCH_SIZE):
            batch = items[index:index + self.BATCH_SIZE]
            batch_num = index // self.BATCH_SIZE + 1
            await self.repository.batch_upsert_online_list_nodes(batch, now)
            logger.info(
                "node_list_snapshot: dim_asl_node_detail upsert from online_list batch=%s/%s size=%s",
                batch_num,
                total_batches,
                len(batch),
            )

    async def _mark_offline_nodes(self, nodes: list[dict]) -> None:
        """将本轮在线列表外的节点标记为离线。"""
        online_node_ids = sorted({int(node["node_id"]) for node in nodes if node.get("node_id") is not None})
        if not online_node_ids:
            logger.warning("node_list_snapshot: 在线列表解析结果为空，跳过 dim_asl_node_detail 离线归并")
            return

        await self.repository.mark_nodes_offline_except(online_node_ids)
        logger.info(
            "node_list_snapshot: dim_asl_node_detail offline merge completed online_nodes=%s",
            len(online_node_ids),
        )

    async def _refresh_topology_queue(self, nodes: list[dict]) -> None:
        valid_nodes = [
            (int(node["node_id"]), int(node.get("link_count", 0) or 0))
            for node in nodes
            if int(node.get("link_count", 0) or 0) > 1
        ]
        if not valid_nodes:
            await self.context.priority_queue.clear()
            logger.info("node_list_snapshot: no nodes eligible for topology queue")
            return

        lock_acquired = await self.context.priority_queue.acquire_batch_lock()
        if not lock_acquired:
            raise RuntimeError("node_list_snapshot failed to acquire topology queue batch lock")

        try:
            await self.context.priority_queue.clear()
            total_nodes = len(valid_nodes)
            total_batches = (total_nodes + self.BATCH_SIZE - 1) // self.BATCH_SIZE
            for index in range(0, total_nodes, self.BATCH_SIZE):
                batch = valid_nodes[index:index + self.BATCH_SIZE]
                batch_num = index // self.BATCH_SIZE + 1
                added_count = await self.context.priority_queue.batch_enqueue(batch)
                logger.info(
                    "node_list_snapshot: topology queue refreshed batch=%s/%s added=%s",
                    batch_num,
                    total_batches,
                    added_count,
                )
        finally:
            await self.context.priority_queue.release_batch_lock()

    async def _filter_geo_changed_items(
        self,
        items: list[NodeOnlineListItem],
    ) -> list[NodeOnlineListItem]:
        """仅保留地理字段发生变化的节点。"""

        if not items:
            return []

        # 1. 批量读取 dim_asl_node_detail 当前地理字段，避免逐条查库。
        current_geo_map = await self.repository.get_dim_nodes_geo_map(items)

        # 2. 逐条比较经纬度与地理增强字段，只保留确实发生变化的节点。
        changed_items = [
            item
            for item in items
            if self._is_geo_changed(item, current_geo_map.get(int(item.node_id)))
        ]

        # 3. 打印本轮差异检测结果，便于观察优化效果。
        logger.info(
            "node_list_snapshot: 地理字段差异检测完成，总节点数=%s，需更新节点数=%s，跳过节点数=%s",
            len(items),
            len(changed_items),
            len(items) - len(changed_items),
        )
        return changed_items

    @staticmethod
    def _is_geo_changed(item: NodeOnlineListItem, current: dict | None) -> bool:
        """判断在线节点的地理字段是否发生变化。"""

        if current is None:
            return True

        # 1. 归一化经纬度，避免 None / 数值类型差异导致误判。
        new_latitude = NodeListSnapshotService._normalize_float(item.latitude)
        new_longitude = NodeListSnapshotService._normalize_float(item.longitude)
        current_latitude = NodeListSnapshotService._normalize_float(current.get("latitude"))
        current_longitude = NodeListSnapshotService._normalize_float(current.get("longitude"))

        # 2. 归一化字符串字段，统一空值比较口径。
        new_country = NodeListSnapshotService._normalize_text(item.geo_country_code)
        new_continent = NodeListSnapshotService._normalize_text(item.continent)
        new_city = NodeListSnapshotService._normalize_text(item.city)
        current_country = NodeListSnapshotService._normalize_text(current.get("country"))
        current_continent = NodeListSnapshotService._normalize_text(current.get("continent"))
        current_city = NodeListSnapshotService._normalize_text(current.get("city"))

        # 3. 只要任一字段变化，就认为本节点需要更新。
        return any(
            (
                new_latitude != current_latitude,
                new_longitude != current_longitude,
                new_country != current_country,
                new_continent != current_continent,
                new_city != current_city,
            )
        )

    @staticmethod
    def _normalize_float(value: float | int | str | None) -> float | None:
        """统一经纬度比较口径。"""

        if value in (None, ""):
            return None
        return float(value)

    @staticmethod
    def _normalize_text(value: str | None) -> str:
        """统一文本字段比较口径。"""

        return str(value or "").strip()

    async def close(self) -> None:
        await self.source_components.client.close()
