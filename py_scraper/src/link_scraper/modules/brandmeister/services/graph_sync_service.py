"""BrandMeister batch Neo4j synchronization service."""

from __future__ import annotations

import logging

from ..models.domain import BrandMeisterRelationSnapshot
from ..repositories import (
    BrandMeisterGraphRepository,
    BrandMeisterMySQLRepository,
)
from ..source import BrandMeisterMapper
from ....utils.neo4j_topology_task_repository import Neo4jTopologyTaskRepository
from ....utils.neo4j_topology_write_lock import Neo4jTopologyWriteLock

logger = logging.getLogger(__name__)


class BrandMeisterGraphSyncService:
    """Rebuild one BrandMeister topology slice from current-batch ODS data."""

    SUPPORTED_TASKS = {"device_master", "cluster", "talkgroup"}
    def __init__(self, context) -> None:
        self.context = context
        self.mysql_repository = BrandMeisterMySQLRepository(
            context.relational_storage_manager,
            context.clickhouse_storage_manager,
        )
        self.graph_repository = BrandMeisterGraphRepository(context.graph_storage_manager)
        self.topology_task_repository = Neo4jTopologyTaskRepository(context.relational_storage_manager)
        self.write_lock = Neo4jTopologyWriteLock(context.redis_client)
        self.mapper = BrandMeisterMapper()

    async def sync_if_ready(self, batch_no: str, source_task_name: str) -> bool:
        if source_task_name not in self.SUPPORTED_TASKS:
            return False

        graph_task_name = self._graph_task_name(source_task_name)
        lock_token = await self.write_lock.acquire(f"{batch_no}:brandmeister:{source_task_name}")
        try:
            await self.sync_batch(batch_no, source_task_name)
            await self.topology_task_repository.mark_success(batch_no, "brandmeister", graph_task_name)
            return True
        except Exception as exc:
            await self.topology_task_repository.mark_failed(
                batch_no,
                "brandmeister",
                graph_task_name,
                f"{type(exc).__name__}: {exc}",
            )
            logger.error(
                "BrandMeister graph sync failed, batch_no=%s, task=%s, error=%s",
                batch_no,
                source_task_name,
                exc,
                exc_info=True,
            )
            return False
        finally:
            await self.write_lock.release(lock_token)

    async def sync_batch(self, batch_no: str, source_task_name: str) -> None:
        if source_task_name == "device_master":
            await self._sync_device_master_batch(batch_no)
            return
        if source_task_name == "cluster":
            await self._sync_cluster_batch(batch_no)
            return
        if source_task_name == "talkgroup":
            await self._sync_talkgroup_batch(batch_no)
            return
        raise ValueError(f"Unsupported BrandMeister graph sync task: {source_task_name}")

    async def _sync_device_master_batch(self, batch_no: str) -> None:
        masters = await self.mysql_repository.load_master_snapshots(batch_no)
        devices = await self.mysql_repository.load_device_snapshots(batch_no)
        relations = self._dedupe_relations(
            self.mapper.map_device_master_relations(devices),
            lambda relation: f"{relation.device_type}|{relation.device_id}|{relation.master_id}",
        )

        logger.info(
            "BrandMeister graph sync device_master started, batch_no=%s, masters=%s, devices=%s",
            batch_no,
            len(masters),
            len(devices),
        )
        await self.graph_repository.upsert_masters(masters)
        await self.graph_repository.upsert_devices(devices)
        await self.graph_repository.sync_device_master_edges(relations)
        logger.info("BrandMeister graph sync device_master finished, batch_no=%s", batch_no)

    async def _sync_cluster_batch(self, batch_no: str) -> None:
        clusters = await self.mysql_repository.load_cluster_snapshots(batch_no)
        relations = self._dedupe_relations(
            self.mapper.map_cluster_master_relations(clusters),
            lambda relation: f"{relation.cluster_id}|{relation.master_id}",
        )

        logger.info(
            "BrandMeister graph sync cluster started, batch_no=%s, clusters=%s",
            batch_no,
            len(clusters),
        )
        await self.graph_repository.upsert_clusters(clusters)
        await self.graph_repository.sync_cluster_master_edges(relations)
        logger.info("BrandMeister graph sync cluster finished, batch_no=%s", batch_no)

    async def _sync_talkgroup_batch(self, batch_no: str) -> None:
        talkgroups = await self.mysql_repository.load_talkgroup_snapshots(batch_no)
        relations = await self.mysql_repository.load_talkgroup_device_relations(batch_no)
        relations_by_tg: dict[int, list[BrandMeisterRelationSnapshot]] = {}
        for relation in self._dedupe_relations(
            relations,
            lambda relation: f"{relation.device_id}|{relation.tg_id}|{relation.slot}",
        ):
            if relation.tg_id is None:
                continue
            relations_by_tg.setdefault(relation.tg_id, []).append(relation)

        logger.info(
            "BrandMeister graph sync talkgroup started, batch_no=%s, talkgroups=%s, relations=%s",
            batch_no,
            len(talkgroups),
            len(relations),
        )
        await self.graph_repository.upsert_talkgroups(talkgroups)
        for talkgroup in talkgroups:
            await self.graph_repository.sync_talkgroup_edges(
                talkgroup,
                relations_by_tg.get(talkgroup.tg_id, []),
            )
        logger.info("BrandMeister graph sync talkgroup finished, batch_no=%s", batch_no)

    @staticmethod
    def _graph_task_name(source_task_name: str) -> str:
        return f"graph_sync_{source_task_name}"

    @staticmethod
    def _dedupe_relations(relations: list[BrandMeisterRelationSnapshot], key_builder) -> list[BrandMeisterRelationSnapshot]:
        deduped: dict[str, BrandMeisterRelationSnapshot] = {}
        for relation in relations:
            deduped[key_builder(relation)] = relation
        return list(deduped.values())
