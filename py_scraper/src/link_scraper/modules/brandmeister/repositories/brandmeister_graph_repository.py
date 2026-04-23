"""BrandMeister Neo4j repository。"""

from __future__ import annotations

from datetime import timedelta

from ..models.domain import (
    BrandMeisterClusterSnapshot,
    BrandMeisterDeviceSnapshot,
    BrandMeisterMasterSnapshot,
    BrandMeisterRelationSnapshot,
    BrandMeisterTalkgroupSnapshot,
)
from ..utils import batch_no_to_datetime


class BrandMeisterGraphRepository:
    """负责 BrandMeister Neo4j 节点和时态边写入。"""

    NODE_BATCH_SIZE = 500
    RELATION_BATCH_SIZE = 1000

    def __init__(self, graph_manager) -> None:
        self.graph_manager = graph_manager

    async def upsert_devices(self, devices: list[BrandMeisterDeviceSnapshot]) -> None:
        if not devices:
            return
        for batch in self._chunks(devices, self.NODE_BATCH_SIZE):
            await self.graph_manager.execute_write(
            """
            UNWIND $nodes AS node
            MERGE (d:bm_device {device_type: node.device_type, node_id: node.node_id})
            SET d.callsign = node.callsign,
                d.hardware = node.hardware,
                d.firmware = node.firmware,
                d.terminal_type = node.terminal_type,
                d.agent = node.agent,
                d.tx = node.tx,
                d.rx = node.rx,
                d.colorcode = node.colorcode,
                d.status_code = node.status_code,
                d.status_text = node.status_text,
                d.master_id = node.master_id,
                d.country = node.country,
                d.continent = node.continent,
                d.city = node.city,
                d.lat = node.lat,
                d.lon = node.lon,
                d.website = node.website,
                d.pep = node.pep,
                d.agl = node.agl,
                d.priorityDescription = node.priorityDescription,
                d.description = node.description,
                d.last_batch_no = node.batch_no,
                d.update_time = node.update_time,
                d.create_time = coalesce(d.create_time, node.create_time)
            """,
            nodes=[
                {
                    "device_type": device.device_type,
                    "node_id": device.node_id,
                    "callsign": device.callsign,
                    "hardware": device.hardware,
                    "firmware": device.firmware,
                    "terminal_type": device.terminal_type,
                    "agent": device.agent,
                    "tx": device.tx,
                    "rx": device.rx,
                    "colorcode": device.colorcode,
                    "status_code": device.status_code,
                    "status_text": device.status_text,
                    "master_id": device.master_id,
                    "country": device.country,
                    "continent": device.continent,
                    "city": device.city,
                    "lat": device.lat,
                    "lon": device.lon,
                    "website": device.website,
                    "pep": device.pep,
                    "agl": device.agl,
                    "priorityDescription": device.priority_description,
                    "description": device.description,
                    "batch_no": device.batch_no,
                    "create_time": device.snapshot_time.isoformat(),
                    "update_time": device.snapshot_time.isoformat(),
                }
                for device in batch
            ],
        )

    async def upsert_masters(self, masters: list[BrandMeisterMasterSnapshot]) -> None:
        if not masters:
            return
        for batch in self._chunks(masters, self.NODE_BATCH_SIZE):
            await self.graph_manager.execute_write(
            """
            UNWIND $nodes AS node
            MERGE (m:bm_master {master_id: node.master_id})
            SET m.country = node.country,
                m.address = node.address,
                m.connections = node.connections,
                m.last_batch_no = node.batch_no,
                m.update_time = node.update_time,
                m.create_time = coalesce(m.create_time, node.create_time)
            """,
            nodes=[
                {
                    "master_id": master.master_id,
                    "country": master.country,
                    "address": master.address,
                    "connections": master.connections,
                    "batch_no": master.batch_no,
                    "create_time": master.snapshot_time.isoformat(),
                    "update_time": master.snapshot_time.isoformat(),
                }
                for master in batch
            ],
        )

    async def upsert_clusters(self, clusters: list[BrandMeisterClusterSnapshot]) -> None:
        if not clusters:
            return
        for batch in self._chunks(clusters, self.NODE_BATCH_SIZE):
            await self.graph_manager.execute_write(
            """
            UNWIND $nodes AS node
            MERGE (c:bm_cluster {cluster_id: node.cluster_id})
            SET c.name = node.name,
                c.master_id = node.master_id,
                c.country = node.country,
                c.talkgroup = node.talkgroup,
                c.repeaters_only = node.repeaters_only,
                c.connections = node.connections,
                c.last_batch_no = node.batch_no,
                c.update_time = node.update_time,
                c.create_time = coalesce(c.create_time, node.create_time)
            """,
            nodes=[
                {
                    "cluster_id": cluster.cluster_id,
                    "name": cluster.name,
                    "master_id": cluster.master_id,
                    "country": cluster.country,
                    "talkgroup": cluster.talkgroup,
                    "repeaters_only": cluster.repeaters_only,
                    "connections": cluster.connections,
                    "batch_no": cluster.batch_no,
                    "create_time": cluster.snapshot_time.isoformat(),
                    "update_time": cluster.snapshot_time.isoformat(),
                }
                for cluster in batch
            ],
        )

    async def upsert_talkgroups(self, talkgroups: list[BrandMeisterTalkgroupSnapshot]) -> None:
        if not talkgroups:
            return
        for batch in self._chunks(talkgroups, self.NODE_BATCH_SIZE):
            await self.graph_manager.execute_write(
            """
            UNWIND $nodes AS node
            MERGE (tg:bm_talkgroup {tg_id: node.tg_id})
            SET tg.name = node.name,
                tg.country = node.country,
                tg.connections = node.connections,
                tg.last_batch_no = node.batch_no,
                tg.update_time = node.update_time,
                tg.create_time = coalesce(tg.create_time, node.create_time)
            """,
            nodes=[
                {
                    "tg_id": talkgroup.tg_id,
                    "name": talkgroup.name,
                    "country": talkgroup.country,
                    "connections": talkgroup.connections,
                    "batch_no": talkgroup.batch_no,
                    "create_time": talkgroup.snapshot_time.isoformat(),
                    "update_time": talkgroup.snapshot_time.isoformat(),
                }
                for talkgroup in batch
            ],
        )

    async def sync_device_master_edges(self, relations: list[BrandMeisterRelationSnapshot]) -> None:
        await self._sync_device_master_edges(relations)

    async def sync_cluster_master_edges(self, relations: list[BrandMeisterRelationSnapshot]) -> None:
        await self._sync_cluster_master_edges(relations)

    async def sync_talkgroup_edges(
        self,
        talkgroup: BrandMeisterTalkgroupSnapshot,
        relations: list[BrandMeisterRelationSnapshot],
    ) -> None:
        active_device_ids = [relation.device_id for relation in relations if relation.device_id is not None]

        for batch in self._chunks(relations, self.RELATION_BATCH_SIZE):
            await self.graph_manager.execute_write(
                """
                UNWIND $relations AS rel
                MATCH (d:bm_device {node_id: rel.device_id})
                MATCH (tg:bm_talkgroup {tg_id: rel.tg_id})
                OPTIONAL MATCH (d)-[existing:BM_DEVICE_ACTIVE_ON_TG]->(tg)
                WHERE existing.end_time IS NULL
                FOREACH (_ IN CASE WHEN existing IS NULL THEN [1] ELSE [] END |
                    CREATE (d)-[:BM_DEVICE_ACTIVE_ON_TG {
                        start_time: rel.start_time,
                        end_time: null,
                        batch_no: rel.batch_no,
                        source: rel.source,
                        slot: rel.slot,
                        create_time: rel.start_time,
                        update_time: rel.start_time
                    }]->(tg)
                )
                FOREACH (_ IN CASE WHEN existing IS NOT NULL THEN [1] ELSE [] END |
                    SET existing.batch_no = rel.batch_no,
                        existing.source = rel.source,
                        existing.slot = rel.slot,
                        existing.update_time = rel.start_time
                )
                """,
                relations=[self._relation_params(relation) for relation in batch],
            )

        await self.graph_manager.execute_write(
            """
            MATCH (d:bm_device)-[r:BM_DEVICE_ACTIVE_ON_TG]->(tg:bm_talkgroup {tg_id: $tg_id})
            WHERE r.end_time IS NULL
              AND NOT d.node_id IN $active_device_ids
            SET r.end_time = $end_time,
                r.update_time = $closed_at
            """,
            tg_id=talkgroup.tg_id,
            active_device_ids=active_device_ids,
            end_time=self._previous_hour_iso(talkgroup.batch_no),
            closed_at=talkgroup.snapshot_time.isoformat(),
        )

    async def _sync_device_master_edges(self, relations: list[BrandMeisterRelationSnapshot]) -> None:
        if not relations:
            return
        if len(relations) > self.RELATION_BATCH_SIZE:
            for batch in self._chunks(relations, self.RELATION_BATCH_SIZE):
                await self._sync_device_master_edges(batch)
            return

        await self.graph_manager.execute_write(
            """
            UNWIND $relations AS rel
            MATCH (d:bm_device {device_type: rel.device_type, node_id: rel.device_id})
            MATCH (m:bm_master {master_id: rel.master_id})
            OPTIONAL MATCH (d)-[existing:BM_DEVICE_ON_MASTER]->(m)
            WHERE existing.end_time IS NULL
            FOREACH (_ IN CASE WHEN existing IS NULL THEN [1] ELSE [] END |
                CREATE (d)-[:BM_DEVICE_ON_MASTER {
                    start_time: rel.start_time,
                    end_time: null,
                    batch_no: rel.batch_no,
                    source: rel.source,
                    create_time: rel.start_time,
                    update_time: rel.start_time
                }]->(m)
            )
            FOREACH (_ IN CASE WHEN existing IS NOT NULL THEN [1] ELSE [] END |
                SET existing.batch_no = rel.batch_no,
                    existing.source = rel.source,
                    existing.update_time = rel.start_time
            )
            """,
            relations=[self._relation_params(relation) for relation in relations],
        )

        device_scope = [
            {"device_type": relation.device_type, "device_id": relation.device_id}
            for relation in relations
        ]
        active_keys = [
            f"{relation.device_type}|{relation.device_id}|{relation.master_id}"
            for relation in relations
        ]
        first_relation = relations[0]
        await self.graph_manager.execute_write(
            """
            UNWIND $device_scope AS scope
            MATCH (d:bm_device {device_type: scope.device_type, node_id: scope.device_id})-[r:BM_DEVICE_ON_MASTER]->(m:bm_master)
            WHERE r.end_time IS NULL
              AND NOT (toString(scope.device_type) + '|' + toString(scope.device_id) + '|' + toString(m.master_id)) IN $active_keys
            SET r.end_time = $end_time,
                r.update_time = $closed_at
            """,
            device_scope=device_scope,
            active_keys=active_keys,
            end_time=self._previous_hour_iso(first_relation.batch_no),
            closed_at=first_relation.start_time,
        )

    async def _sync_cluster_master_edges(self, relations: list[BrandMeisterRelationSnapshot]) -> None:
        if not relations:
            return
        if len(relations) > self.RELATION_BATCH_SIZE:
            for batch in self._chunks(relations, self.RELATION_BATCH_SIZE):
                await self._sync_cluster_master_edges(batch)
            return

        await self.graph_manager.execute_write(
            """
            UNWIND $relations AS rel
            MATCH (c:bm_cluster {cluster_id: rel.cluster_id})
            MATCH (m:bm_master {master_id: rel.master_id})
            OPTIONAL MATCH (c)-[existing:BM_CLUSTER_ON_MASTER]->(m)
            WHERE existing.end_time IS NULL
            FOREACH (_ IN CASE WHEN existing IS NULL THEN [1] ELSE [] END |
                CREATE (c)-[:BM_CLUSTER_ON_MASTER {
                    start_time: rel.start_time,
                    end_time: null,
                    batch_no: rel.batch_no,
                    source: rel.source,
                    create_time: rel.start_time,
                    update_time: rel.start_time
                }]->(m)
            )
            FOREACH (_ IN CASE WHEN existing IS NOT NULL THEN [1] ELSE [] END |
                SET existing.batch_no = rel.batch_no,
                    existing.source = rel.source,
                    existing.update_time = rel.start_time
            )
            """,
            relations=[self._relation_params(relation) for relation in relations],
        )

        cluster_scope = [relation.cluster_id for relation in relations if relation.cluster_id is not None]
        active_keys = [
            f"{relation.cluster_id}|{relation.master_id}"
            for relation in relations
        ]
        first_relation = relations[0]
        await self.graph_manager.execute_write(
            """
            UNWIND $cluster_ids AS cluster_id
            MATCH (c:bm_cluster {cluster_id: cluster_id})-[r:BM_CLUSTER_ON_MASTER]->(m:bm_master)
            WHERE r.end_time IS NULL
              AND NOT (toString(cluster_id) + '|' + toString(m.master_id)) IN $active_keys
            SET r.end_time = $end_time,
                r.update_time = $closed_at
            """,
            cluster_ids=cluster_scope,
            active_keys=active_keys,
            end_time=self._previous_hour_iso(first_relation.batch_no),
            closed_at=first_relation.start_time,
        )

    @staticmethod
    def _relation_params(relation: BrandMeisterRelationSnapshot) -> dict:
        return {
            "device_type": relation.device_type,
            "device_id": relation.device_id,
            "master_id": relation.master_id,
            "cluster_id": relation.cluster_id,
            "tg_id": relation.tg_id,
            "slot": relation.slot,
            "batch_no": relation.batch_no,
            "start_time": relation.start_time,
            "source": relation.source,
        }

    @staticmethod
    def _previous_hour_iso(batch_no: str) -> str:
        return (batch_no_to_datetime(batch_no) - timedelta(hours=1)).isoformat()

    @staticmethod
    def _chunks(items, batch_size: int):
        for index in range(0, len(items), batch_size):
            yield items[index:index + batch_size]
