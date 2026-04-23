"""Global Neo4j topology write lock."""

from __future__ import annotations

import asyncio


class Neo4jTopologyWriteLock:
    """Serialize Neo4j topology writes across all data sources."""

    LOCK_KEY = "neo4j:topology:write_lock"
    LOCK_TTL_SECONDS = 60 * 30
    RETRY_INTERVAL_SECONDS = 2

    def __init__(self, redis_client) -> None:
        self.redis_client = redis_client

    async def acquire(self, token: str) -> str:
        while True:
            locked = await self.redis_client.set(
                self.LOCK_KEY,
                token,
                nx=True,
                ex=self.LOCK_TTL_SECONDS,
            )
            if locked:
                return token
            await asyncio.sleep(self.RETRY_INTERVAL_SECONDS)

    async def release(self, token: str) -> None:
        current_token = await self.redis_client.get(self.LOCK_KEY)
        if isinstance(current_token, bytes):
            current_token = current_token.decode("utf-8", errors="ignore")
        if current_token == token:
            await self.redis_client.delete(self.LOCK_KEY)
