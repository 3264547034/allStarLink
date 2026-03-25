"""批次号管理器。"""

import logging
from datetime import datetime

import redis.asyncio as redis

logger = logging.getLogger(__name__)


class BatchManager:
    """管理跨 source 共享的小时级批次号。"""

    def __init__(self, redis_client: redis.Redis):
        self.redis_client = redis_client
        self.current_batch_key = "batch:current_hour"

    async def get_current_batch_no(self) -> str | None:
        try:
            return await self.redis_client.get(self.current_batch_key)
        except Exception as exc:
            logger.error("从 Redis 获取批次号失败: %s", exc)
            return None

    async def create_next_batch_no(self) -> str:
        """返回当前自然小时的全局批次号。"""
        return await self.get_or_create_current_hour_batch_no()

    async def set_batch_no(self, batch_no: str) -> None:
        try:
            await self.redis_client.set(self.current_batch_key, batch_no)
            await self.redis_client.set(self._hour_key(batch_no), batch_no)
        except Exception as exc:
            logger.error("设置批次号失败: %s", exc)
            raise

    async def get_or_create_current_hour_batch_no(self, now: datetime | None = None) -> str:
        hour_batch_no = self._format_hour_batch_no(now)
        hour_key = self._hour_key(hour_batch_no)

        try:
            existing = await self.redis_client.get(hour_key)
            if existing:
                await self.redis_client.set(self.current_batch_key, existing)
                return existing

            created = await self.redis_client.set(hour_key, hour_batch_no, nx=True)
            if created:
                await self.redis_client.set(self.current_batch_key, hour_batch_no)
                return hour_batch_no

            existing = await self.redis_client.get(hour_key)
            if existing:
                await self.redis_client.set(self.current_batch_key, existing)
                return existing
        except Exception as exc:
            logger.error("创建小时批次号失败: %s", exc)
            raise

        await self.redis_client.set(self.current_batch_key, hour_batch_no)
        return hour_batch_no

    async def initialize_batch_no(self, mysql_manager=None) -> str:
        return await self.get_or_create_current_hour_batch_no()

    async def get_or_create_batch_no(self, mysql_manager=None) -> str:
        return await self.get_or_create_current_hour_batch_no()

    @staticmethod
    def parse_batch_no(batch_no: str) -> tuple[str, str]:
        if len(batch_no) != 10:
            raise ValueError(f"批次号格式错误: {batch_no}")
        return batch_no, ""

    @staticmethod
    def _format_hour_batch_no(now: datetime | None = None) -> str:
        current = now or datetime.now()
        return current.strftime("%Y%m%d%H")

    @staticmethod
    def _hour_key(hour_batch_no: str) -> str:
        return f"batch:hour:{hour_batch_no}"
