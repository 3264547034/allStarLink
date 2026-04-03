"""BrandMeister realtime client。"""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Any

import aiohttp

from ....config.settings import BrandmeisterSourceConfig, NetworkRuntimeConfig

logger = logging.getLogger(__name__)


class BrandMeisterRealtimeClient:
    """抓取 BrandMeister infoService 实时列表。"""

    def __init__(
        self,
        source_config: BrandmeisterSourceConfig,
        network_config: NetworkRuntimeConfig,
    ) -> None:
        self.source_config = source_config
        self.network_config = network_config
        self.session: aiohttp.ClientSession | None = None

    async def fetch_repeater_hotspot_payload(self) -> list[dict[str, Any]]:
        return await self._emit_event("getList", "list")

    async def fetch_terminal_payload(self) -> list[dict[str, Any]]:
        return await self._emit_event("getTerminal", "terminal")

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
        session = await self._get_session()
        request = getattr(session, method)

        for attempt in range(self.network_config.max_retries):
            try:
                response = await request(self.source_config.realtime_url, **kwargs)
                if response.status == 429:
                    response.release()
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
