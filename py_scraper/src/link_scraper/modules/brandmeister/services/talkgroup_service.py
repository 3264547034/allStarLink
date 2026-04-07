"""BrandMeister talkgroup service."""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass

from ..repositories import (
    BrandMeisterGraphRepository,
    BrandMeisterMySQLRepository,
    BrandMeisterRedisRepository,
)
from ..source import BrandMeisterMapper, BrandMeisterRestClient
from ..utils import batch_no_to_datetime

logger = logging.getLogger(__name__)


@dataclass
class TalkgroupBatchStats:
    processed_count: int = 0
    failed_count: int = 0


@dataclass
class TalkgroupFetchResult:
    talkgroup: object | None = None
    relations: list | None = None
    processed: bool = False
    failed: bool = False
    retry_payload: dict | None = None


class BrandMeisterTalkgroupService:
    TASK_NAME = "talkgroup"
    TALKGROUP_FETCH_TIMEOUT_SECONDS = 60.0
    RETRY_MAX_ATTEMPTS = 3
    RETRY_IDLE_SLEEP_SECONDS = 1.0

    def __init__(self, context) -> None:
        self.context = context
        self.mapper = BrandMeisterMapper()
        self.rest_client = BrandMeisterRestClient(
            context.settings.brandmeister.source,
            context.settings.network,
            context.brandmeister_rate_limiter,
        )
        self.batch_size = max(1, context.settings.brandmeister.source.talkgroup_batch_size)
        self.parallel_workers = max(1, getattr(context.settings.brandmeister, "max_parallel_jobs", 1))
        self.redis_repository = BrandMeisterRedisRepository(context.redis_client)
        self.mysql_repository = BrandMeisterMySQLRepository(context.relational_storage_manager)
        self.graph_repository = BrandMeisterGraphRepository(context.graph_storage_manager)
        self._flush_lock = asyncio.Lock()

    async def capture_and_sync(self, batch_no: str) -> None:
        talkgroups = await self.rest_client.fetch_talkgroups()
        current_items = sorted(int(tg_id) for tg_id in talkgroups.keys())
        await self.redis_repository.clear_stale_batches(self.TASK_NAME, batch_no)
        await self._ensure_current_batch_seeded(batch_no, current_items)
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
        main_done = asyncio.Event()
        retry_task = asyncio.create_task(
            self._consume_retry_queue(batch_no, talkgroups, main_done),
            name=f"brandmeister.talkgroup.retry.{batch_no}",
        )

        try:
            main_stats = await self._consume_main_queue(batch_no, talkgroups)
        finally:
            main_done.set()

        retry_stats = await retry_task
        processed_count = main_stats.processed_count + retry_stats.processed_count
        failed_count = main_stats.failed_count + retry_stats.failed_count

        await self.redis_repository.clear_batch(self.TASK_NAME, batch_no)
        await self.redis_repository.update_batch_meta(
            batch_no,
            status="SUCCESS",
            done_count=processed_count,
            failed_count=failed_count,
        )
        if update_status:
            await self.redis_repository.set_task_status(
                self.TASK_NAME,
                batch_no,
                "SUCCESS",
                done_count=processed_count,
                failed_count=failed_count,
            )

    async def _consume_main_queue(
        self,
        batch_no: str,
        talkgroups: dict[str, str],
    ) -> TalkgroupBatchStats:
        stats = TalkgroupBatchStats()
        talkgroup_batch = []
        relation_batches = []

        while True:
            tg_ids = await self._dequeue_queue_batch(batch_no)
            if not tg_ids:
                break

            results = await asyncio.gather(
                *(self._fetch_talkgroup_result(batch_no, tg_id, talkgroups) for tg_id in tg_ids)
            )
            for result in results:
                stats.processed_count += int(result.processed)
                stats.failed_count += int(result.failed)
                if result.retry_payload:
                    await self.redis_repository.enqueue_json_retry_item(
                        self.TASK_NAME,
                        batch_no,
                        result.retry_payload,
                    )
                    continue
                if result.talkgroup is None:
                    continue
                talkgroup_batch.append(result.talkgroup)
                relation_batches.append((result.talkgroup, result.relations or []))
                if len(talkgroup_batch) >= self.batch_size:
                    await self._flush_talkgroup_batch(talkgroup_batch, relation_batches)
                    talkgroup_batch = []
                    relation_batches = []

        if talkgroup_batch:
            await self._flush_talkgroup_batch(talkgroup_batch, relation_batches)

        return stats

    async def _consume_retry_queue(
        self,
        batch_no: str,
        talkgroups: dict[str, str],
        main_done: asyncio.Event,
    ) -> TalkgroupBatchStats:
        stats = TalkgroupBatchStats()
        talkgroup_batch = []
        relation_batches = []

        while True:
            retry_payload = await self.redis_repository.dequeue_json_retry_item(self.TASK_NAME, batch_no)
            if retry_payload is None:
                if main_done.is_set() and await self.redis_repository.get_retry_size(self.TASK_NAME, batch_no) == 0:
                    break
                await asyncio.sleep(self.RETRY_IDLE_SLEEP_SECONDS)
                continue

            tg_id, attempt = self._parse_retry_payload(retry_payload)
            result = await self._fetch_talkgroup_result(
                batch_no,
                tg_id,
                talkgroups,
                retry_attempt=attempt,
                retry_mode=True,
            )
            stats.processed_count += int(result.processed)
            stats.failed_count += int(result.failed)
            if result.retry_payload:
                await self.redis_repository.enqueue_json_retry_item(
                    self.TASK_NAME,
                    batch_no,
                    result.retry_payload,
                )
                continue
            if result.talkgroup is None:
                continue
            talkgroup_batch.append(result.talkgroup)
            relation_batches.append((result.talkgroup, result.relations or []))
            if len(talkgroup_batch) >= self.batch_size:
                await self._flush_talkgroup_batch(talkgroup_batch, relation_batches)
                talkgroup_batch = []
                relation_batches = []

        if talkgroup_batch:
            await self._flush_talkgroup_batch(talkgroup_batch, relation_batches)

        return stats

    async def _dequeue_queue_batch(self, batch_no: str) -> list[int]:
        tg_ids: list[int] = []
        for _ in range(self.parallel_workers):
            tg_id = await self.redis_repository.dequeue_queue_item(self.TASK_NAME, batch_no)
            if tg_id is None:
                break
            tg_ids.append(tg_id)
        return tg_ids

    async def _fetch_talkgroup_result(
        self,
        batch_no: str,
        tg_id: int,
        talkgroups: dict[str, str],
        *,
        retry_attempt: int = 0,
        retry_mode: bool = False,
    ) -> TalkgroupFetchResult:
        try:
            snapshot_time = batch_no_to_datetime(batch_no)
            devices_payload = await asyncio.wait_for(
                self.rest_client.fetch_talkgroup_devices(tg_id),
                timeout=self.TALKGROUP_FETCH_TIMEOUT_SECONDS,
            )
            talkgroup = self.mapper.map_talkgroup(
                str(tg_id),
                talkgroups.get(str(tg_id), str(tg_id)),
                batch_no,
                snapshot_time,
                len(devices_payload),
            )
            if talkgroup is None:
                return TalkgroupFetchResult()
            relations = self.mapper.map_talkgroup_relations(talkgroup, devices_payload)
            return TalkgroupFetchResult(
                talkgroup=talkgroup,
                relations=relations,
                processed=True,
            )
        except asyncio.TimeoutError:
            next_attempt = retry_attempt + 1
            logger.error(
                "BrandMeister TalkGroup 鑺傜偣鑾峰彇瓒呮椂锛歜atch_no=%s锛宼g_id=%s锛宎ttempt=%s/%s锛宼imeout=%ss",
                batch_no,
                tg_id,
                next_attempt,
                self.RETRY_MAX_ATTEMPTS,
                self.TALKGROUP_FETCH_TIMEOUT_SECONDS,
            )
            if next_attempt < self.RETRY_MAX_ATTEMPTS:
                return TalkgroupFetchResult(
                    retry_payload={"tg_id": tg_id, "attempt": next_attempt}
                )
            logger.error(
                "BrandMeister TalkGroup 閲嶈瘯鑰楀敖锛歜atch_no=%s锛宼g_id=%s",
                batch_no,
                tg_id,
            )
            return TalkgroupFetchResult(failed=True)
        except Exception as exc:
            logger.error(
                "BrandMeister TalkGroup 浠诲姟鎵ц澶辫触锛歜atch_no=%s锛宼g_id=%s锛宺etry_mode=%s锛岄敊璇師鍥?%s",
                batch_no,
                tg_id,
                retry_mode,
                exc,
                exc_info=True,
            )
            return TalkgroupFetchResult(failed=True)

    async def _flush_talkgroup_batch(self, talkgroups, relation_batches) -> None:
        async with self._flush_lock:
            try:
                await self.mysql_repository.upsert_talkgroup_snapshots(talkgroups)
                await self.graph_repository.upsert_talkgroups(talkgroups)
                for talkgroup, relations in relation_batches:
                    await self.graph_repository.sync_talkgroup_edges(talkgroup, relations)
            except Exception as exc:
                logger.error(
                    "BrandMeister TalkGroup 浠诲姟鎵ц澶辫触锛歜atch_no=%s锛宼g_id鏍锋湰=%s锛岄敊璇師鍥?%s",
                    talkgroups[0].batch_no if talkgroups else "鏈煡",
                    self._summarize_talkgroup_ids(talkgroups),
                    exc,
                    exc_info=True,
                )
                raise

    @staticmethod
    def _parse_retry_payload(payload) -> tuple[int, int]:
        if isinstance(payload, dict):
            tg_id = int(payload.get("tg_id") or 0)
            attempt = int(payload.get("attempt") or 0)
            return tg_id, attempt
        return int(payload), 0

    @staticmethod
    def _summarize_talkgroup_ids(talkgroups, limit: int = 5) -> str:
        talkgroup_ids = [str(talkgroup.tg_id) for talkgroup in talkgroups[:limit]]
        if not talkgroup_ids:
            return "none"
        if len(talkgroups) > limit:
            return f"{', '.join(talkgroup_ids)} ... total={len(talkgroups)}"
        return ", ".join(talkgroup_ids)
