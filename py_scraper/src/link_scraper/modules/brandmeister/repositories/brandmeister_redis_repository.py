"""BrandMeister Redis repository。"""

from __future__ import annotations

import json
from datetime import datetime

from ..models.domain import BrandMeisterBatchState


class BrandMeisterRedisRepository:
    """负责 BrandMeister 任务状态、队列和补偿批次。"""

    EXPIRE_TTL_SECONDS = 3 * 60 * 60

    def __init__(self, redis_client) -> None:
        self.redis = redis_client

    async def set_task_status(
        self,
        task_name: str,
        batch_no: str,
        status: str,
        **extra,
    ) -> None:
        payload = {
            "task_name": task_name,
            "batch_no": batch_no,
            "status": status,
            "updated_at": datetime.now().isoformat(),
            **extra,
        }
        await self.redis.set(
            self._task_status_key(task_name, batch_no),
            json.dumps(payload, ensure_ascii=True),
        )
        await self._expire_keys(self._task_status_key(task_name, batch_no))

    async def get_task_status(
        self,
        task_name: str,
        batch_no: str,
    ) -> BrandMeisterBatchState | None:
        raw = await self.redis.get(self._task_status_key(task_name, batch_no))
        if not raw:
            return None

        try:
            payload = json.loads(raw)
        except (TypeError, ValueError, json.JSONDecodeError):
            return None

        return BrandMeisterBatchState(
            task_name=str(payload.get("task_name", task_name) or task_name),
            batch_no=str(payload.get("batch_no", batch_no) or batch_no),
            status=str(payload.get("status", "") or ""),
            expected_count=int(payload.get("expected_count", 0) or 0),
            done_count=int(payload.get("done_count", 0) or 0),
            failed_count=int(payload.get("failed_count", 0) or 0),
            last_error=str(payload.get("last_error", "") or ""),
        )

    async def update_batch_meta(self, batch_no: str, **fields) -> None:
        payload = {
            "batch_no": batch_no,
            "updated_at": datetime.now().isoformat(),
            **fields,
        }
        await self.redis.set(
            self._batch_meta_key(batch_no),
            json.dumps(payload, ensure_ascii=True),
        )
        await self._expire_keys(self._batch_meta_key(batch_no))

    async def enqueue_items(self, task_name: str, batch_no: str, items: list[int]) -> None:
        if not items:
            return
        queue_key = self._queue_key(task_name, batch_no)
        pending_batches_key = self._pending_batches_key(task_name)
        await self.redis.rpush(queue_key, *[str(item) for item in items])
        await self.redis.sadd(pending_batches_key, batch_no)
        await self._expire_keys(queue_key, pending_batches_key)

    async def enqueue_retry_item(self, task_name: str, batch_no: str, item: int) -> None:
        retry_key = self._retry_key(task_name, batch_no)
        pending_batches_key = self._pending_batches_key(task_name)
        await self.redis.rpush(retry_key, str(item))
        await self.redis.sadd(pending_batches_key, batch_no)
        await self._expire_keys(retry_key, pending_batches_key)

    async def enqueue_json_items(
        self,
        task_name: str,
        batch_no: str,
        items: list[dict],
    ) -> None:
        if not items:
            return
        queue_key = self._queue_key(task_name, batch_no)
        pending_batches_key = self._pending_batches_key(task_name)
        serialized = [json.dumps(item, ensure_ascii=True) for item in items]
        await self.redis.rpush(queue_key, *serialized)
        await self.redis.sadd(pending_batches_key, batch_no)
        await self._expire_keys(queue_key, pending_batches_key)

    async def enqueue_json_retry_item(self, task_name: str, batch_no: str, item: dict) -> None:
        retry_key = self._retry_key(task_name, batch_no)
        pending_batches_key = self._pending_batches_key(task_name)
        await self.redis.rpush(
            retry_key,
            json.dumps(item, ensure_ascii=True),
        )
        await self.redis.sadd(pending_batches_key, batch_no)
        await self._expire_keys(retry_key, pending_batches_key)

    async def dequeue_retry_item(self, task_name: str, batch_no: str) -> int | None:
        retry_key = self._retry_key(task_name, batch_no)
        value = await self.redis.lpop(retry_key)
        if value is not None:
            await self._expire_keys(retry_key, self._pending_batches_key(task_name))
        return int(value) if value is not None else None

    async def dequeue_queue_item(self, task_name: str, batch_no: str) -> int | None:
        queue_key = self._queue_key(task_name, batch_no)
        value = await self.redis.lpop(queue_key)
        if value is not None:
            await self._expire_keys(queue_key, self._pending_batches_key(task_name))
        return int(value) if value is not None else None

    async def dequeue_json_retry_item(self, task_name: str, batch_no: str) -> dict | None:
        retry_key = self._retry_key(task_name, batch_no)
        value = await self.redis.lpop(retry_key)
        if value is None:
            return None
        await self._expire_keys(retry_key, self._pending_batches_key(task_name))
        return json.loads(value)

    async def dequeue_json_queue_item(self, task_name: str, batch_no: str) -> dict | None:
        queue_key = self._queue_key(task_name, batch_no)
        value = await self.redis.lpop(queue_key)
        if value is None:
            return None
        await self._expire_keys(queue_key, self._pending_batches_key(task_name))
        return json.loads(value)

    async def list_pending_batches(self, task_name: str) -> list[str]:
        batches = await self.redis.smembers(self._pending_batches_key(task_name))
        return sorted(str(batch) for batch in batches)

    async def get_queue_size(self, task_name: str, batch_no: str) -> int:
        return int(await self.redis.llen(self._queue_key(task_name, batch_no)))

    async def get_retry_size(self, task_name: str, batch_no: str) -> int:
        return int(await self.redis.llen(self._retry_key(task_name, batch_no)))

    async def clear_batch(self, task_name: str, batch_no: str) -> None:
        await self.redis.delete(self._queue_key(task_name, batch_no))
        await self.redis.delete(self._retry_key(task_name, batch_no))
        await self.redis.srem(self._pending_batches_key(task_name), batch_no)

    async def clear_stale_batches(self, task_name: str, keep_batch_no: str) -> list[str]:
        stale_batches = [
            batch_no
            for batch_no in await self.list_pending_batches(task_name)
            if batch_no != keep_batch_no
        ]
        for batch_no in stale_batches:
            await self.clear_batch(task_name, batch_no)
        return stale_batches

    async def _expire_keys(self, *keys: str) -> None:
        for key in keys:
            await self.redis.expire(key, self.EXPIRE_TTL_SECONDS)

    @staticmethod
    def _task_status_key(task_name: str, batch_no: str) -> str:
        return f"bm:task:status:{task_name}:{batch_no}"

    @staticmethod
    def _queue_key(task_name: str, batch_no: str) -> str:
        return f"bm:queue:{task_name}:{batch_no}"

    @staticmethod
    def _retry_key(task_name: str, batch_no: str) -> str:
        return f"bm:retry:{task_name}:{batch_no}"

    @staticmethod
    def _batch_meta_key(batch_no: str) -> str:
        return f"bm:batch:meta:{batch_no}"

    @staticmethod
    def _pending_batches_key(task_name: str) -> str:
        return f"bm:pending_batches:{task_name}"
