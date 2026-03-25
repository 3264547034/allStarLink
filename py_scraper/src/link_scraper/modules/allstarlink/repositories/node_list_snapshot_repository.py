"""`node_list_snapshot` 任务的数据访问实现。"""

import json
import logging
from dataclasses import asdict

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
