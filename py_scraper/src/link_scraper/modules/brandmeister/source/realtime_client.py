"""BrandMeister realtime client。"""

from __future__ import annotations

import asyncio
import json
import logging
import random
from typing import Any

import aiohttp

from ....config.settings import BrandmeisterSourceConfig, NetworkRuntimeConfig
from ....utils.proxy import resolve_proxy_url
from ....utils.rate_limiter import RateLimiter

logger = logging.getLogger(__name__)


class BrandMeisterRealtimeClient:
    """抓取 BrandMeister infoService 实时列表。"""

    EVENT_MAX_RETRIES = 3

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

    async def fetch_repeater_hotspot_payload(self) -> list[dict[str, Any]]:
        return await self._fetch_event_payload("getList", "list")

    async def fetch_terminal_payload(self) -> list[dict[str, Any]]:
        return await self._fetch_event_payload("getTerminal", "terminal")

    async def close(self) -> None:
        if self.session:
            await self.session.close()
            self.session = None

    async def _emit_event(self, event_name: str, response_event: str) -> list[dict[str, Any]]:
        sid = await self._handshake()
        await self._open_socket(sid)

        await self._request(
            "post",
            params={"EIO": 4, "transport": "polling", "sid": sid},
            data=f'42["{event_name}",{{}}]',
            headers={"Content-Type": "text/plain;charset=UTF-8"},
        )
        poll_response = await self._request(
            "get",
            params={"EIO": 4, "transport": "polling", "sid": sid},
        )
        body = await poll_response.text()
        packet_start = body.find(f'42["{response_event}",')
        if packet_start == -1:
            raise ValueError(f"Unexpected realtime response for {response_event}: {body[:200]}")

        payload = json.loads(body[packet_start + 2 :])
        if not isinstance(payload, list) or len(payload) != 2 or payload[0] != response_event:
            raise ValueError(f"Unexpected event payload for {response_event}: {payload!r}")

        records = payload[1]
        if not isinstance(records, list):
            raise ValueError(f"Unexpected event record type: {type(records).__name__}")
        return records

    async def _fetch_event_payload(
        self,
        event_name: str,
        response_event: str,
    ) -> list[dict[str, Any]]:
        last_error: Exception | None = None

        for attempt in range(self.EVENT_MAX_RETRIES):
            try:
                return await self._emit_event(event_name, response_event)
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                last_error = exc
                logger.warning(
                    "brandmeister.realtime: event failed event=%s attempt=%s/%s error=%s",
                    response_event,
                    attempt + 1,
                    self.EVENT_MAX_RETRIES,
                    exc,
                )
                if attempt < self.EVENT_MAX_RETRIES - 1:
                    await asyncio.sleep(self.network_config.retry_backoff ** (attempt + 1))

        raise RuntimeError(
            f"BrandMeister realtime event failed: {response_event}"
        ) from last_error

    async def _handshake(self) -> str:
        response = await self._request(
            "get",
            params={"EIO": 4, "transport": "polling"},
        )
        body = await response.text()
        if not body.startswith("0"):
            raise ValueError(f"Unexpected handshake payload: {body[:200]}")

        payload = json.loads(body[1:])
        sid = payload.get("sid")
        if not sid:
            raise ValueError("BrandMeister realtime handshake missing sid")
        return str(sid)

    async def _open_socket(self, sid: str) -> None:
        await self._request(
            "post",
            params={"EIO": 4, "transport": "polling", "sid": sid},
            data="40",
            headers={"Content-Type": "text/plain;charset=UTF-8"},
        )
        poll = await self._request(
            "get",
            params={"EIO": 4, "transport": "polling", "sid": sid},
        )
        body = await poll.text()
        if not body.startswith("40"):
            raise ValueError(f"Unexpected socket open payload: {body[:200]}")

    async def _request(self, method: str, **kwargs):
        for attempt in range(self.network_config.max_retries):
            try:
                session = await self._get_session()
                request = getattr(session, method)
                await self._wait_for_request_slot()
                response = await request(
                    self.source_config.realtime_url,
                    proxy=self._proxy_url(),
                    **kwargs,
                )
                if response.status == 429:
                    logger.warning(
                        "brandmeister.realtime: rate limited method=%s cooldown=%ss",
                        method,
                        self.network_config.cooldown_429,
                    )
                    response.release()
                    await self._reset_session()
                    await asyncio.sleep(self.network_config.cooldown_429)
                    continue
                response.raise_for_status()
                return response
            except Exception as exc:
                logger.warning(
                    "brandmeister.realtime: request failed method=%s attempt=%s/%s error=%s",
                    method,
                    attempt + 1,
                    self.network_config.max_retries,
                    exc,
                )
                if attempt < self.network_config.max_retries - 1:
                    await asyncio.sleep(self.network_config.retry_backoff ** (attempt + 1))
        raise RuntimeError(f"BrandMeister realtime request failed: {method}")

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
