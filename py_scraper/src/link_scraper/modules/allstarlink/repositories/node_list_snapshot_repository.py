"""`node_list_snapshot` 任务的数据访问实现。"""

import json
import logging
from dataclasses import asdict
from datetime import datetime

from ..models.domain import NodeListSnapshot, NodeOnlineListItem

logger = logging.getLogger(__name__)


class NodeListSnapshotRepository:
    """只维护 Redis 中的最新节点列表摘要。"""

    BATCH_SIZE = 500

    def __init__(self, redis_client, mysql_manager) -> None:
        self.redis_client = redis_client
        self.mysql_manager = mysql_manager
        self.snapshot_key = "allstarlink:node_list_snapshot:last_summary"

    async def save(self, snapshot: NodeListSnapshot) -> None:
        payload = asdict(snapshot)
        payload["captured_at"] = snapshot.captured_at.isoformat()
        await self.redis_client.set(self.snapshot_key, json.dumps(payload, ensure_ascii=True))

    async def get_last_summary(self) -> NodeListSnapshot | None:
        raw = await self.redis_client.get(self.snapshot_key)
        if not raw:
            return None
        try:
            payload = json.loads(raw)
        except (TypeError, ValueError, json.JSONDecodeError):
            logger.warning("node_list_snapshot: Redis 最新摘要解析失败")
            return None

        captured_at_raw = payload.get("captured_at")
        try:
            captured_at = datetime.fromisoformat(captured_at_raw) if captured_at_raw else None
        except (TypeError, ValueError):
            captured_at = None

        if captured_at is None:
            return None

        return NodeListSnapshot(
            source_name=str(payload.get("source_name", "allstarlink") or "allstarlink"),
            batch_no=str(payload.get("batch_no", "") or ""),
            status=str(payload.get("status", "") or ""),
            captured_at=captured_at,
            node_count=int(payload.get("node_count", 0) or 0),
            connected_node_count=int(payload.get("connected_node_count", 0) or 0),
        )

    async def update_status(self, batch_no: str, status: str) -> NodeListSnapshot | None:
        summary = await self.get_last_summary()
        if not summary or summary.batch_no != batch_no:
            return None

        updated = NodeListSnapshot(
            source_name=summary.source_name,
            batch_no=summary.batch_no,
            status=status,
            captured_at=summary.captured_at,
            node_count=summary.node_count,
            connected_node_count=summary.connected_node_count,
        )
        await self.save(updated)
        return updated

    async def insert_online_list(self, items: list[NodeOnlineListItem]) -> None:
        query = """
            INSERT INTO ods_asl_node_online_list
            (node_id, batch_no, callsign, frequency, tone, location, country,
             site_name, affiliation, connections, latitude, longitude)
            VALUES
            (:node_id, :batch_no, :callsign, :frequency, :tone, :location, :country,
             :site_name, :affiliation, :connections, :latitude, :longitude)
        """
        params_list = [
            {
                "node_id": item.node_id,
                "batch_no": item.batch_no,
                "callsign": item.callsign,
                "frequency": item.frequency,
                "tone": item.tone,
                "location": item.location,
                "country": item.country,
                "site_name": item.site_name,
                "affiliation": item.affiliation,
                "connections": item.connections,
                "latitude": item.latitude,
                "longitude": item.longitude,
            }
            for item in items
        ]
        await self._execute_many_in_batches(
            query,
            params_list,
            log_prefix="node_list_snapshot: online_list 批量写入",
        )

    async def get_dim_nodes_geo_map(self, items: list[NodeOnlineListItem]) -> dict[int, dict]:
        """批量查询 dim_nodes 中当前在线节点的地理字段。"""

        if not items:
            return {}

        # 1. 先抽取并去重当前在线节点 ID，避免重复查询。
        node_ids = sorted({int(item.node_id) for item in items})
        node_ids_sql = ",".join(str(node_id) for node_id in node_ids)

        # 2. 只查询本轮在线节点对应的地理字段，避免扫全表。
        query = f"""
            SELECT node_id, latitude, longitude, country, continent, city
            FROM dim_nodes
            WHERE node_id IN ({node_ids_sql})
        """
        rows = await self.mysql_manager.execute_query(query) or []

        # 3. 转成 node_id -> 字段字典，供 service 层做差异比较。
        result = {
            int(row["node_id"]): {
                "latitude": row.get("latitude"),
                "longitude": row.get("longitude"),
                "country": row.get("country"),
                "continent": row.get("continent"),
                "city": row.get("city"),
            }
            for row in rows
        }
        logger.info(
            "node_list_snapshot: dim_nodes_geo 当前值查询完成，在线节点数=%s，命中节点数=%s",
            len(node_ids),
            len(result),
        )
        return result

    async def update_dim_nodes_geo(self, items: list[NodeOnlineListItem]) -> None:
        query = """
            UPDATE dim_nodes
            SET latitude = :latitude,
                longitude = :longitude,
                country = :country,
                continent = :continent,
                city = :city
            WHERE node_id = :node_id
        """
        params_list = [
            {
                "node_id": item.node_id,
                "latitude": item.latitude,
                "longitude": item.longitude,
                "country": item.geo_country_code,
                "continent": item.continent,
                "city": item.city,
            }
            for item in items
        ]
        await self._execute_many_in_batches(
            query,
            params_list,
            log_prefix="node_list_snapshot: dim_nodes_geo 批量更新",
        )

    async def _execute_many_in_batches(
        self,
        query: str,
        params_list: list[dict],
        log_prefix: str,
    ) -> None:
        if not params_list:
            return

        total = len(params_list)
        total_batches = (total + self.BATCH_SIZE - 1) // self.BATCH_SIZE
        for index in range(0, total, self.BATCH_SIZE):
            batch = params_list[index:index + self.BATCH_SIZE]
            batch_no = index // self.BATCH_SIZE + 1
            await self.mysql_manager.execute_many(query, batch)
            logger.info(
                "%s 第 %s/%s 批完成，batch_size=%s",
                log_prefix,
                batch_no,
                total_batches,
                len(batch),
            )
