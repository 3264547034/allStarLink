"""BrandMeister talkgroup service."""

from __future__ import annotations

import asyncio
import logging
import time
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


@dataclass
class TalkgroupFlushBatch:
    talkgroups: list
    relation_batches: list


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
            context.bm_talkgroup_rate_limiter,
        )
        self.batch_size = max(1, context.settings.brandmeister.source.talkgroup_batch_size)
        self.parallel_workers = max(1, getattr(context.settings.brandmeister, "max_parallel_jobs", 1))
        self.redis_repository = BrandMeisterRedisRepository(context.redis_client)
        self.mysql_repository = BrandMeisterMySQLRepository(
            context.relational_storage_manager,
            context.clickhouse_storage_manager,
        )
        self.graph_repository = BrandMeisterGraphRepository(context.graph_storage_manager)
        self._flush_lock = asyncio.Lock()
        self._flush_error: Exception | None = None

    async def capture_and_sync(self, batch_no: str) -> None:
        logger.info("BrandMeister TalkGroup任务：开始抓取 TalkGroup 列表，batch_no=%s", batch_no)
        talkgroups = await self.rest_client.fetch_talkgroups()
        current_items = sorted(int(tg_id) for tg_id in talkgroups.keys())
        logger.info(
            "BrandMeister TalkGroup任务：TalkGroup 列表抓取完成，batch_no=%s，TalkGroup数=%s",
            batch_no,
            len(current_items),
        )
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
        # 1. 启动主消费、重试消费和异步落库 worker。
        # 2. 主消费和重试消费只负责抓取与组装 flush 批次，不直接等待落库。
        # 3. 所有 flush 队列排空后，再统一清理批次并更新成功状态。
        main_done = asyncio.Event()
        flush_queue: asyncio.Queue[TalkgroupFlushBatch | None] = asyncio.Queue()
        self._flush_error = None
        logger.info("BrandMeister TalkGroup任务：开始处理主队列与重试队列，batch_no=%s", batch_no)
        flush_task = asyncio.create_task(
            self._run_flush_worker(batch_no, flush_queue),
            name=f"brandmeister.talkgroup.flush.{batch_no}",
        )
        retry_task = asyncio.create_task(
            self._consume_retry_queue(batch_no, talkgroups, main_done, flush_queue),
            name=f"brandmeister.talkgroup.retry.{batch_no}",
        )

        try:
            main_stats = await self._consume_main_queue(batch_no, talkgroups, flush_queue)
        finally:
            main_done.set()

        try:
            retry_stats = await retry_task
            await self._wait_for_flush_completion(batch_no, flush_queue, flush_task)
        finally:
            if not flush_task.done():
                flush_task.cancel()
                await asyncio.gather(flush_task, return_exceptions=True)

        self._raise_if_flush_failed()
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
        logger.info(
            "BrandMeister TalkGroup任务：处理完成，batch_no=%s，成功数=%s，失败数=%s",
            batch_no,
            processed_count,
            failed_count,
        )

    async def _consume_main_queue(
        self,
        batch_no: str,
        talkgroups: dict[str, str],
        flush_queue: asyncio.Queue[TalkgroupFlushBatch | None],
    ) -> TalkgroupBatchStats:
        stats = TalkgroupBatchStats()
        talkgroup_batch = []
        relation_batches = []

        while True:
            self._raise_if_flush_failed()
            tg_ids = await self._dequeue_queue_batch(batch_no)
            if not tg_ids:
                logger.debug("BrandMeister TalkGroup: 主消费队列已空，batch_no=%s", batch_no)
                break

            logger.debug(
                "BrandMeister TalkGroup: 从主消费队列取出 %s 个任务，batch_no=%s，tg_ids=%s",
                len(tg_ids),
                batch_no,
                tg_ids,
            )

            results = await asyncio.gather(
                *(self._fetch_talkgroup_result(batch_no, tg_id, talkgroups) for tg_id in tg_ids)
            )
            for result in results:
                self._raise_if_flush_failed()
                stats.processed_count += int(result.processed)
                stats.failed_count += int(result.failed)
                if result.retry_payload:
                    logger.debug(
                        "BrandMeister TalkGroup: 主消费任务进入重试队列，batch_no=%s，retry_payload=%s",
                        batch_no,
                        result.retry_payload,
                    )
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
                    logger.debug(
                        "BrandMeister TalkGroup: 主消费队列触发批量落库入队，batch_no=%s，batch_size=%s，tg_ids=%s",
                        batch_no,
                        len(talkgroup_batch),
                        [talkgroup.tg_id for talkgroup in talkgroup_batch],
                    )
                    await self._enqueue_flush_batch(batch_no, flush_queue, talkgroup_batch, relation_batches)
                    talkgroup_batch = []
                    relation_batches = []

        if talkgroup_batch:
            logger.debug(
                "BrandMeister TalkGroup: 主消费队列处理收尾批次，batch_no=%s，batch_size=%s，tg_ids=%s",
                batch_no,
                len(talkgroup_batch),
                [talkgroup.tg_id for talkgroup in talkgroup_batch],
            )
            await self._enqueue_flush_batch(batch_no, flush_queue, talkgroup_batch, relation_batches)

        return stats

    async def _consume_retry_queue(
        self,
        batch_no: str,
        talkgroups: dict[str, str],
        main_done: asyncio.Event,
        flush_queue: asyncio.Queue[TalkgroupFlushBatch | None],
    ) -> TalkgroupBatchStats:
        stats = TalkgroupBatchStats()
        talkgroup_batch = []
        relation_batches = []

        while True:
            self._raise_if_flush_failed()
            retry_payload = await self.redis_repository.dequeue_json_retry_item(self.TASK_NAME, batch_no)
            if retry_payload is None:
                if main_done.is_set() and await self.redis_repository.get_retry_size(self.TASK_NAME, batch_no) == 0:
                    logger.debug("BrandMeister TalkGroup: 重试队列已空，batch_no=%s", batch_no)
                    break
                await asyncio.sleep(self.RETRY_IDLE_SLEEP_SECONDS)
                continue

            tg_id, attempt = self._parse_retry_payload(retry_payload)
            logger.debug(
                "BrandMeister TalkGroup: 从重试队列取出任务，batch_no=%s，tg_id=%s，attempt=%s",
                batch_no,
                tg_id,
                attempt,
            )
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
                logger.debug(
                    "BrandMeister TalkGroup: 重试任务再次进入重试队列，batch_no=%s，retry_payload=%s",
                    batch_no,
                    result.retry_payload,
                )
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
                logger.debug(
                    "BrandMeister TalkGroup: 重试队列触发批量落库入队，batch_no=%s，batch_size=%s，tg_ids=%s",
                    batch_no,
                    len(talkgroup_batch),
                    [talkgroup.tg_id for talkgroup in talkgroup_batch],
                )
                await self._enqueue_flush_batch(batch_no, flush_queue, talkgroup_batch, relation_batches)
                talkgroup_batch = []
                relation_batches = []

        if talkgroup_batch:
            logger.debug(
                "BrandMeister TalkGroup: 重试队列处理收尾批次，batch_no=%s，batch_size=%s，tg_ids=%s",
                batch_no,
                len(talkgroup_batch),
                [talkgroup.tg_id for talkgroup in talkgroup_batch],
            )
            await self._enqueue_flush_batch(batch_no, flush_queue, talkgroup_batch, relation_batches)

        return stats

    async def _enqueue_flush_batch(
        self,
        batch_no: str,
        flush_queue: asyncio.Queue[TalkgroupFlushBatch | None],
        talkgroups: list,
        relation_batches: list,
    ) -> None:
        # 1. 入队前先检查异步落库 worker 是否已经失败。
        # 2. 复制当前批次内容，避免后续清空列表时影响后台落库。
        # 3. 单 worker 串行消费 flush 队列，保证最终落库顺序稳定。
        self._raise_if_flush_failed()
        await flush_queue.put(
            TalkgroupFlushBatch(
                talkgroups=list(talkgroups),
                relation_batches=list(relation_batches),
            )
        )
        logger.debug(
            "BrandMeister TalkGroup: flush 批次已入队，batch_no=%s，batch_size=%s，tg_ids=%s",
            batch_no,
            len(talkgroups),
            [talkgroup.tg_id for talkgroup in talkgroups],
        )

    async def _run_flush_worker(
        self,
        batch_no: str,
        flush_queue: asyncio.Queue[TalkgroupFlushBatch | None],
    ) -> None:
        logger.info("BrandMeister TalkGroup: 异步落库 worker 启动，batch_no=%s", batch_no)
        while True:
            flush_batch = await flush_queue.get()
            try:
                if flush_batch is None:
                    logger.info("BrandMeister TalkGroup: 异步落库 worker 停止，batch_no=%s", batch_no)
                    return
                await self._flush_talkgroup_batch(
                    flush_batch.talkgroups,
                    flush_batch.relation_batches,
                )
            except Exception as exc:
                self._flush_error = exc
                logger.error(
                    "BrandMeister TalkGroup: 异步落库 worker 执行失败，batch_no=%s，错误原因=%s",
                    batch_no,
                    exc,
                    exc_info=True,
                )
                return
            finally:
                flush_queue.task_done()

    async def _wait_for_flush_completion(
        self,
        batch_no: str,
        flush_queue: asyncio.Queue[TalkgroupFlushBatch | None],
        flush_task: asyncio.Task,
    ) -> None:
        # 1. 等待所有已入队 flush 批次执行完成。
        # 2. 发送停止哨兵，让落库 worker 在排空队列后有序退出。
        # 3. 如果中途出现落库异常，这里会抛出异常并阻止批次误标成功。
        await flush_queue.join()
        self._raise_if_flush_failed()
        logger.info("BrandMeister TalkGroup: flush 队列已排空，batch_no=%s", batch_no)
        await flush_queue.put(None)
        await flush_task
        self._raise_if_flush_failed()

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
            logger.debug(
                "BrandMeister TalkGroup: 开始消费任务，batch_no=%s，tg_id=%s，retry_mode=%s，retry_attempt=%s",
                batch_no,
                tg_id,
                retry_mode,
                retry_attempt,
            )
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
                "BrandMeister TalkGroup: 节点获取超时，batch_no=%s，tg_id=%s，attempt=%s/%s，timeout=%ss",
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
                "BrandMeister TalkGroup: 重试耗尽，batch_no=%s，tg_id=%s",
                batch_no,
                tg_id,
            )
            return TalkgroupFetchResult(failed=True)
        except Exception as exc:
            logger.error(
                "BrandMeister TalkGroup: 任务执行失败，batch_no=%s，tg_id=%s，retry_mode=%s，错误原因=%s",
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
                # 1. 记录 flush 开始时间，便于观察单批次持久化耗时。
                # 2. 先写 MySQL 和 TalkGroup 节点，再同步每个 TalkGroup 的设备关系。
                # 3. 统一输出耗时日志，便于定位消费停顿是否发生在落库阶段。
                started_at = time.perf_counter()
                relations = [
                    relation
                    for _talkgroup, relations in relation_batches
                    for relation in relations
                ]
                await self.mysql_repository.upsert_talkgroup_snapshots(talkgroups, relations)
                elapsed_seconds = time.perf_counter() - started_at
                logger.info(
                    "BrandMeister TalkGroup: 批量落库完成，batch_no=%s，talkgroup数=%s，耗时=%.2f秒",
                    talkgroups[0].batch_no if talkgroups else "unknown",
                    len(talkgroups),
                    elapsed_seconds,
                )
            except Exception as exc:
                logger.error(
                    "BrandMeister TalkGroup: 批量落库失败，batch_no=%s，tg_id样本=%s，错误原因=%s",
                    talkgroups[0].batch_no if talkgroups else "unknown",
                    self._summarize_talkgroup_ids(talkgroups),
                    exc,
                    exc_info=True,
                )
                raise

    def _raise_if_flush_failed(self) -> None:
        if self._flush_error is not None:
            raise RuntimeError("BrandMeister TalkGroup 异步落库失败") from self._flush_error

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
