"""Redis FIFO 队列封装。"""

import logging
from typing import Iterable, Optional

import redis.asyncio as redis

from ..config.constants import TASK_QUEUE_SUFFIX, TASK_SET_SUFFIX

logger = logging.getLogger(__name__)


class RedisFifoQueue:
    """基于 Redis List + Set 的 FIFO 队列。"""

    def __init__(self, redis_client: redis.Redis, queue_name: str) -> None:
        self.redis = redis_client
        self.queue_name = (queue_name or "default").strip().lower()
        self.queue_key = f"{self.queue_name}:{TASK_QUEUE_SUFFIX}"
        self.task_set_key = f"{self.queue_name}:{TASK_SET_SUFFIX}"

    async def enqueue(self, node_id: int) -> bool:
        """将节点放入队尾。"""

        try:
            # 1. 先检查集合中是否已存在，避免重复节点无限堆积。
            # 2. 节点不存在时再写入队尾和去重集合。
            # 3. 返回值用于上层统计本轮实际新增数量。
            exists = await self.redis.sismember(self.task_set_key, str(node_id))
            if exists:
                return False

            await self.redis.rpush(self.queue_key, str(node_id))
            await self.redis.sadd(self.task_set_key, str(node_id))
            return True
        except Exception as exc:
            logger.error("fifo_queue: 节点入队失败 node_id=%s error=%s", node_id, exc, exc_info=True)
            return False

    async def batch_enqueue(self, node_ids: Iterable[int]) -> int:
        """批量将节点放入队尾。"""

        count = 0
        for node_id in node_ids:
            if await self.enqueue(int(node_id)):
                count += 1
        return count

    async def dequeue(self) -> Optional[int]:
        """从队头取出一个节点。"""

        try:
            # 1. 从队头弹出最早入队的节点，保证补偿顺序稳定。
            # 2. 节点出队后立即从去重集合移除，允许失败后重新回队尾。
            result = await self.redis.lpop(self.queue_key)
            if result is None:
                return None

            await self.redis.srem(self.task_set_key, str(result))
            return int(result)
        except Exception as exc:
            logger.error("fifo_queue: 节点出队失败 error=%s", exc, exc_info=True)
            return None

    async def requeue_to_tail(self, node_id: int) -> bool:
        """将失败节点重新放回队尾。"""

        return await self.enqueue(node_id)

    async def get_size(self) -> int:
        """获取当前队列长度。"""

        try:
            return int(await self.redis.llen(self.queue_key))
        except Exception as exc:
            logger.error("fifo_queue: 获取队列长度失败 error=%s", exc, exc_info=True)
            return 0

    async def clear(self) -> None:
        """清空队列和去重集合。"""

        try:
            await self.redis.delete(self.queue_key)
            await self.redis.delete(self.task_set_key)
        except Exception as exc:
            logger.error("fifo_queue: 清空队列失败 error=%s", exc, exc_info=True)

