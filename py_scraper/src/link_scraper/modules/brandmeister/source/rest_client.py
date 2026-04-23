"""BrandMeister REST client。"""

from __future__ import annotations

import asyncio
import logging
import random
from typing import Any
from urllib.parse import urljoin

import aiohttp

from ....config.settings import BrandmeisterSourceConfig, NetworkRuntimeConfig
from ....utils.proxy import resolve_proxy_url
from ....utils.rate_limiter import RateLimiter

logger = logging.getLogger(__name__)


class BrandMeisterRestClient:
    """抓取 BrandMeister 公开 REST API。"""

    def __init__(
        self,
        source_config: BrandmeisterSourceConfig,
        network_config: NetworkRuntimeConfig,
        rate_limiter: RateLimiter,
    ) -> None:
        self.source_config = source_config
        self.network_config = network_config
        self.rate_limiter = rate_limiter
        self.session: aiohttp.ClientSession | None = None

    async def fetch_masters(self) -> list[dict[str, Any]]:
        payload = await self._get_json("master")
        return payload if isinstance(payload, list) else []

    async def fetch_devices_by_master(self, master_id: int) -> list[dict[str, Any]]:
        payload = await self._get_json(f"device/byMaster/{master_id}")
        return payload if isinstance(payload, list) else []

    async def fetch_clusters(self) -> list[dict[str, Any]]:
        payload = await self._get_json("cluster")
        return payload if isinstance(payload, list) else []

    async def fetch_talkgroups(self) -> dict[str, str]:
        payload = await self._get_json("talkgroup")
        if not isinstance(payload, dict):
            return {}
        return {str(key): str(value) for key, value in payload.items()}

    async def fetch_talkgroup_devices(self, tg_id: int) -> list[dict[str, Any]]:
        payload = await self._get_json(f"talkgroup/{tg_id}/devices")
        return payload if isinstance(payload, list) else []

    async def close(self) -> None:
        if self.session:
            await self.session.close()
            self.session = None

    async def _get_json(self, path: str) -> Any:
        url = urljoin(self.source_config.api_base_url, path)

        for attempt in range(self.network_config.max_retries):
            try:
                session = await self._get_session()
                await self._wait_for_request_slot()
                async with session.get(url, proxy=self._proxy_url()) as response:
                    if response.status == 429:
                        logger.warning(
                            "brandmeister.rest: rate limited path=%s cooldown=%ss",
                            path,
                            self.network_config.cooldown_429,
                        )
                        await self._reset_session()
                        await asyncio.sleep(self.network_config.cooldown_429)
                        continue
                    response.raise_for_status()
                    return await response.json()
            except Exception as exc:
                logger.warning(
                    "brandmeister.rest: request failed path=%s attempt=%s/%s error=%s",
                    path,
                    attempt + 1,
                    self.network_config.max_retries,
                    exc,
                )
                if attempt < self.network_config.max_retries - 1:
                    await asyncio.sleep(self.network_config.retry_backoff ** (attempt + 1))
        raise RuntimeError(f"BrandMeister REST request failed: {path}")

    async def _get_session(self) -> aiohttp.ClientSession:
        if not self.session:
            timeout = aiohttp.ClientTimeout(total=self.source_config.request_timeout_seconds)
            self.session = aiohttp.ClientSession(timeout=timeout)
        return self.session

    async def _reset_session(self) -> None:
        if self.session:
            await self.session.close()
            self.session = None

    def _proxy_url(self) -> str | None:
        return resolve_proxy_url(self.network_config)

    async def _wait_for_request_slot(self) -> None:
        while not await self.rate_limiter.can_make_request():
            wait_seconds = max(self.rate_limiter.get_remaining_time(), 0.1)
            await asyncio.sleep(wait_seconds)

        delay = random.uniform(
            self.network_config.request_delay_min,
            self.network_config.request_delay_max,
        )
        if delay > 0:
            await asyncio.sleep(delay)
