"""BrandMeister talkgroup service。"""

from __future__ import annotations

import asyncio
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
        self._compensation_tasks: dict[str, asyncio.Task] = {}

    async def capture_and_sync(self, batch_no: str) -> None:
        talkgroups = await self.rest_client.fetch_talkgroups()
        current_items = sorted(int(tg_id) for tg_id in talkgroups.keys())
        await self._ensure_current_batch_seeded(batch_no, current_items)

        for pending_batch in await self.redis_repository.list_pending_batches(self.TASK_NAME):
            if pending_batch == batch_no:
                continue
            self._ensure_compensation_task(pending_batch, dict(talkgroups))

        await self._process_batch(batch_no, talkgroups, update_status=False)

    async def close(self) -> None:
        await self._cancel_compensation_tasks()
        await self.rest_client.close()

    def _ensure_compensation_task(self, batch_no: str, talkgroups: dict[str, str]) -> None:
        task = self._compensation_tasks.get(batch_no)
        if task and not task.done():
            return

        task = asyncio.create_task(
            self._run_compensation_batch(batch_no, talkgroups),
            name=f"brandmeister.talkgroup.compensation.{batch_no}",
        )
        self._compensation_tasks[batch_no] = task

    async def _run_compensation_batch(
        self,
        batch_no: str,
        talkgroups: dict[str, str],
    ) -> None:
        try:
            await self._process_batch(batch_no, talkgroups, update_status=True)
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            logger.error(
                "BrandMeister TalkGroup 补偿批次执行失败：batch_no=%s，错误原因=%s",
                batch_no,
                exc,
                exc_info=True,
            )
        finally:
            current_task = asyncio.current_task()
            if self._compensation_tasks.get(batch_no) is current_task:
                self._compensation_tasks.pop(batch_no, None)

    async def _cancel_compensation_tasks(self) -> None:
        tasks = list(self._compensation_tasks.values())
        self._compensation_tasks.clear()
        for task in tasks:
            task.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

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
                logger.error(
                    "BrandMeister TalkGroup 任务执行失败：batch_no=%s，tg_id=%s，错误原因=%s",
                    batch_no,
                    tg_id,
                    exc,
                    exc_info=True,
                )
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
        try:
            await self.mysql_repository.upsert_talkgroup_snapshots(talkgroups)
            await self.graph_repository.upsert_talkgroups(talkgroups)
            for talkgroup, relations in relation_batches:
                await self.graph_repository.sync_talkgroup_edges(talkgroup, relations)
        except Exception as exc:
            logger.error(
                "BrandMeister TalkGroup 任务执行失败：batch_no=%s，tg_id样本=%s，错误原因=%s",
                talkgroups[0].batch_no if talkgroups else "未知",
                self._summarize_talkgroup_ids(talkgroups),
                exc,
                exc_info=True,
            )
            raise

    @staticmethod
    def _summarize_talkgroup_ids(talkgroups, limit: int = 5) -> str:
        talkgroup_ids = [str(talkgroup.tg_id) for talkgroup in talkgroups[:limit]]
        if not talkgroup_ids:
            return "无"
        if len(talkgroups) > limit:
            return f"{', '.join(talkgroup_ids)} 等{len(talkgroups)}个TalkGroup"
        return ", ".join(talkgroup_ids)
