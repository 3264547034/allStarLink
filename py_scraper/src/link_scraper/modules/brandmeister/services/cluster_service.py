"""BrandMeister cluster service."""

from __future__ import annotations

import logging
from datetime import datetime

from ..models.domain import BrandMeisterClusterSnapshot
from ..repositories import (
    BrandMeisterGraphRepository,
    BrandMeisterMySQLRepository,
    BrandMeisterRedisRepository,
)
from ..source import BrandMeisterMapper, BrandMeisterRestClient
from ..utils import batch_no_to_datetime

logger = logging.getLogger(__name__)


class BrandMeisterClusterService:
    TASK_NAME = "cluster"

    def __init__(self, context) -> None:
        self.context = context
        self.mapper = BrandMeisterMapper()
        self.rest_client = BrandMeisterRestClient(
            context.settings.brandmeister.source,
            context.settings.network,
            context.bm_cluster_rate_limiter,
        )
        self.redis_repository = BrandMeisterRedisRepository(context.redis_client)
        self.mysql_repository = BrandMeisterMySQLRepository(context.relational_storage_manager)
        self.graph_repository = BrandMeisterGraphRepository(context.graph_storage_manager)

    async def capture_and_sync(self, batch_no: str) -> None:
        snapshot_time = batch_no_to_datetime(batch_no)
        logger.info("BrandMeister 集群任务：开始抓取集群列表，batch_no=%s", batch_no)
        payload = await self.rest_client.fetch_clusters()
        clusters = self.mapper.map_clusters(payload, batch_no, snapshot_time)
        logger.info("BrandMeister 集群任务：集群列表抓取完成，batch_no=%s，集群数=%s", batch_no, len(clusters))

        await self.redis_repository.clear_stale_batches(self.TASK_NAME, batch_no)
        await self._ensure_current_batch_seeded(batch_no, clusters)
        await self._process_batch(batch_no, update_status=False)

    async def close(self) -> None:
        await self.rest_client.close()

    async def _ensure_current_batch_seeded(
        self,
        batch_no: str,
        clusters,
    ) -> None:
        queue_size = await self.redis_repository.get_queue_size(self.TASK_NAME, batch_no)
        retry_size = await self.redis_repository.get_retry_size(self.TASK_NAME, batch_no)
        if queue_size == 0 and retry_size == 0 and clusters:
            await self.redis_repository.enqueue_json_items(
                self.TASK_NAME,
                batch_no,
                [self._serialize_cluster(cluster) for cluster in clusters],
            )
            await self.redis_repository.update_batch_meta(
                batch_no,
                status="RUNNING",
                expected_count=len(clusters),
                done_count=0,
                failed_count=0,
            )

    async def _process_batch(self, batch_no: str, update_status: bool) -> None:
        clusters = []
        processed_count = 0
        logger.info("BrandMeister 集群任务：开始处理队列，batch_no=%s", batch_no)

        while True:
            cluster_payload = await self.redis_repository.dequeue_json_retry_item(self.TASK_NAME, batch_no)
            if cluster_payload is None:
                cluster_payload = await self.redis_repository.dequeue_json_queue_item(self.TASK_NAME, batch_no)
            if cluster_payload is None:
                break

            try:
                clusters.append(self._deserialize_cluster(cluster_payload))
                processed_count += 1
            except Exception as exc:
                logger.error(
                    "BrandMeister 集群任务：队列项反序列化失败，batch_no=%s，cluster_id=%s，master_id=%s，错误原因=%s",
                    batch_no,
                    cluster_payload.get("cluster_id"),
                    cluster_payload.get("master_id"),
                    exc,
                    exc_info=True,
                )
                await self.redis_repository.enqueue_json_retry_item(
                    self.TASK_NAME,
                    batch_no,
                    cluster_payload,
                )
                await self.redis_repository.update_batch_meta(
                    batch_no,
                    status="FAILED",
                    failed_count=1,
                    last_error=str(exc),
                )
                if update_status:
                    await self.redis_repository.set_task_status(
                        self.TASK_NAME,
                        batch_no,
                        "FAILED",
                        failed_count=1,
                        last_error=str(exc),
                    )
                raise

        if clusters:
            try:
                logger.info("BrandMeister 集群任务：开始批量落库，batch_no=%s，集群数=%s", batch_no, len(clusters))
                await self.mysql_repository.persist_cluster_snapshot(clusters)
                await self.graph_repository.upsert_clusters(clusters)
                await self.graph_repository.sync_cluster_master_edges(
                    self.mapper.map_cluster_master_relations(clusters)
                )
            except Exception as exc:
                logger.error(
                    "BrandMeister 集群任务：批量落库失败，batch_no=%s，cluster_id样本=%s，错误原因=%s",
                    batch_no,
                    self._summarize_cluster_ids(clusters),
                    exc,
                    exc_info=True,
                )
                raise

        await self.redis_repository.clear_batch(self.TASK_NAME, batch_no)
        await self.redis_repository.update_batch_meta(
            batch_no,
            status="SUCCESS",
            done_count=processed_count,
            failed_count=0,
        )
        if update_status:
            await self.redis_repository.set_task_status(
                self.TASK_NAME,
                batch_no,
                "SUCCESS",
                done_count=processed_count,
            )
        logger.info("BrandMeister 集群任务：处理完成，batch_no=%s，处理集群数=%s", batch_no, processed_count)

    @staticmethod
    def _serialize_cluster(cluster) -> dict:
        return {
            "batch_no": cluster.batch_no,
            "snapshot_time": cluster.snapshot_time.isoformat(),
            "cluster_id": cluster.cluster_id,
            "name": cluster.name,
            "master_id": cluster.master_id,
            "country": cluster.country,
            "talkgroup": cluster.talkgroup,
            "repeaters_only": cluster.repeaters_only,
            "connections": cluster.connections,
        }

    @staticmethod
    def _deserialize_cluster(payload) -> BrandMeisterClusterSnapshot:
        return BrandMeisterClusterSnapshot(
            batch_no=str(payload["batch_no"]),
            snapshot_time=(
                datetime.fromisoformat(str(payload["snapshot_time"]))
                if payload.get("snapshot_time")
                else batch_no_to_datetime(str(payload["batch_no"]))
            ),
            cluster_id=int(payload["cluster_id"]),
            name=str(payload.get("name", "") or ""),
            master_id=(
                int(payload["master_id"])
                if payload.get("master_id") is not None
                else None
            ),
            country=str(payload.get("country", "") or ""),
            talkgroup=(
                int(payload["talkgroup"])
                if payload.get("talkgroup") is not None
                else None
            ),
            repeaters_only=int(payload.get("repeaters_only", 0) or 0),
            connections=int(payload.get("connections", 0) or 0),
        )

    @staticmethod
    def _summarize_cluster_ids(clusters, limit: int = 5) -> str:
        cluster_ids = [str(cluster.cluster_id) for cluster in clusters[:limit]]
        if not cluster_ids:
            return "none"
        if len(clusters) > limit:
            return f"{', '.join(cluster_ids)} ... total={len(clusters)}"
        return ", ".join(cluster_ids)
