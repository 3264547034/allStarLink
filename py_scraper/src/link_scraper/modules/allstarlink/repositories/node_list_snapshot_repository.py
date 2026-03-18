"""`node_list_snapshot` 任务的数据访问实现。"""

import json
from dataclasses import asdict

from ..models.domain import NodeListSnapshot, NodeOnlineListItem


class NodeListSnapshotRepository:
    """只维护 Redis 中的最新节点列表摘要。"""

    def __init__(self, redis_client, mysql_manager) -> None:
        self.redis_client = redis_client
        self.mysql_manager = mysql_manager
        self.snapshot_key = "allstarlink:node_list_snapshot:last_summary"

    async def save(self, snapshot: NodeListSnapshot) -> None:
        payload = asdict(snapshot)
        payload["captured_at"] = snapshot.captured_at.isoformat()
        await self.redis_client.set(self.snapshot_key, json.dumps(payload, ensure_ascii=True))

    async def insert_online_list(self, items: list[NodeOnlineListItem]) -> None:
        for item in items:
            await self.mysql_manager.execute_statement(
                """
                INSERT INTO ods_asl_node_online_list
                (node_id, batch_no, callsign, frequency, tone, location, country,
                 site_name, affiliation, connections, latitude, longitude)
                VALUES
                (:node_id, :batch_no, :callsign, :frequency, :tone, :location, :country,
                 :site_name, :affiliation, :connections, :latitude, :longitude)
                """,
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
                },
            )

    async def update_dim_nodes_geo(self, items: list[NodeOnlineListItem]) -> None:
        for item in items:
            await self.mysql_manager.execute_statement(
                """
                UPDATE dim_nodes
                SET latitude = :latitude,
                    longitude = :longitude,
                    country = :country,
                    continent = :continent,
                    city = :city
                WHERE node_id = :node_id
                """,
                {
                    "node_id": item.node_id,
                    "latitude": item.latitude,
                    "longitude": item.longitude,
                    "country": item.geo_country_code,
                    "continent": item.continent,
                    "city": item.city,
                },
            )
