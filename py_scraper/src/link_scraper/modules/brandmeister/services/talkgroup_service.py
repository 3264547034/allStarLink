"""BrandMeister talkgroup service。"""

from __future__ import annotations

import logging

from ..repositories import (
    BrandMeisterGraphRepository,
    BrandMeisterMySQLRepository,
    BrandMeisterRedisRepository,
)
from ..source import BrandMeisterMapper, BrandMeisterRestClient
from ..utils import batch_no_to_datetime

logger = logging.getLogger(__name__)


class BrandMeisterTalkgroupService:
    """执行 BrandMeister talkgroup 抓取与补偿消费。"""

    TASK_NAME = "talkgroup"

    def __init__(self, context) -> None:
        self.context = context
        self.mapper = BrandMeisterMapper()
        self.rest_client = BrandMeisterRestClient(
            context.settings.brandmeister.source,
            context.settings.network,
        )
        self.batch_size = max(1, context.settings.brandmeister.source.talkgroup_batch_size)
        self.redis_repository = BrandMeisterRedisRepository(context.redis_client)
        self.mysql_repository = BrandMeisterMySQLRepository(context.relational_storage_manager)
        self.graph_repository = BrandMeisterGraphRepository(context.graph_storage_manager)

    async def capture_and_sync(self, batch_no: str) -> None:
        talkgroups = await self.rest_client.fetch_talkgroups()
        current_items = sorted(int(tg_id) for tg_id in talkgroups.keys())
        await self._ensure_current_batch_seeded(batch_no, current_items)

        for pending_batch in await self.redis_repository.list_pending_batches(self.TASK_NAME):
            if pending_batch == batch_no:
                continue
            try:
                await self._process_batch(pending_batch, talkgroups, update_status=True)
            except Exception:
                logger.exception("brandmeister.talkgroup: compensation batch failed batch_no=%s", pending_batch)

        await self._process_batch(batch_no, talkgroups, update_status=False)

    async def close(self) -> None:
        await self.rest_client.close()

    async def _ensure_current_batch_seeded(self, batch_no: str, talkgroup_ids: list[int]) -> None:
        queue_size = await self.redis_repository.get_queue_size(self.TASK_NAME, batch_no)
        retry_size = await self.redis_repository.get_retry_size(self.TASK_NAME, batch_no)
        if queue_size == 0 and retry_size == 0 and talkgroup_ids:
            await self.redis_repository.enqueue_items(self.TASK_NAME, batch_no, talkgroup_ids)
            await self.redis_repository.update_batch_meta(
                batch_no,
                status="RUNNING",
                expected_count=len(talkgroup_ids),
                done_count=0,
                failed_count=0,
            )

    async def _process_batch(
        self,
        batch_no: str,
        talkgroups: dict[str, str],
        update_status: bool,
    ) -> None:
        processed_count = 0
        talkgroup_batch = []
        relation_batches = []
        while True:
            tg_id = await self.redis_repository.dequeue_retry_item(self.TASK_NAME, batch_no)
            if tg_id is None:
                tg_id = await self.redis_repository.dequeue_queue_item(self.TASK_NAME, batch_no)
            if tg_id is None:
                break

            try:
                snapshot_time = batch_no_to_datetime(batch_no)
                devices_payload = await self.rest_client.fetch_talkgroup_devices(tg_id)
                talkgroup = self.mapper.map_talkgroup(
                    str(tg_id),
                    talkgroups.get(str(tg_id), str(tg_id)),
                    batch_no,
                    snapshot_time,
                    len(devices_payload),
                )
                if talkgroup is None:
                    continue
                relations = self.mapper.map_talkgroup_relations(talkgroup, devices_payload)
                talkgroup_batch.append(talkgroup)
                relation_batches.append((talkgroup, relations))
                processed_count += 1
                if len(talkgroup_batch) >= self.batch_size:
                    await self._flush_talkgroup_batch(talkgroup_batch, relation_batches)
                    talkgroup_batch = []
                    relation_batches = []
            except Exception as exc:
                await self.redis_repository.enqueue_retry_item(self.TASK_NAME, batch_no, tg_id)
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

        if talkgroup_batch:
            await self._flush_talkgroup_batch(talkgroup_batch, relation_batches)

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

    async def _flush_talkgroup_batch(self, talkgroups, relation_batches) -> None:
        await self.mysql_repository.upsert_talkgroup_snapshots(talkgroups)
        await self.graph_repository.upsert_talkgroups(talkgroups)
        for talkgroup, relations in relation_batches:
            await self.graph_repository.sync_talkgroup_edges(talkgroup, relations)
