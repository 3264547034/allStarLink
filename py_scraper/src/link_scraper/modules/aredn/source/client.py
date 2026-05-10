"""AREDN 聚合接口客户端。"""

import asyncio
import json
import logging
from typing import Optional

import aiohttp

from ....config.settings import ArednSourceConfig, NetworkRuntimeConfig
from ....utils.proxy import resolve_proxy_url
from ..models.payload import ArednWorldMapPayload

logger = logging.getLogger(__name__)


class ArednClient:
    """负责抓取 AREDN 世界地图聚合快照。"""

    def __init__(self, source_config: ArednSourceConfig, network_config: NetworkRuntimeConfig) -> None:
        self.source_config = source_config
        self.network_config = network_config
        self.session: Optional[aiohttp.ClientSession] = None

    async def fetch_node_list(self) -> Optional[ArednWorldMapPayload]:
        """获取 AREDN 世界地图聚合快照。

        从 AREDN 官方接口抓取 out.json，包含所有在线节点的完整信息。

        Returns:
            AREDN 世界地图 payload，失败返回 None
        """
        logger.info("aredn.online_snapshot: 开始抓取 out.json")
        payload = await self._request_json_with_retries()
        if not isinstance(payload, dict):
            return None
        worldmap_payload = ArednWorldMapPayload.from_dict(payload)
        logger.info("aredn.online_snapshot: 抓取 out.json 成功，节点数=%s", len(worldmap_payload.nodes))
        return worldmap_payload

    async def fetch_node_online_map(self):
        """获取节点地图原始响应（Protocol 占位符）。

        AREDN 数据源不需要此方法，仅为满足 SourceClient Protocol 接口约束。
        AREDN 使用 fetch_node_list() 获取包含地图信息的聚合快照。

        Returns:
            None（不支持）
        """
        return None

    async def fetch_node_detail(self, node_id: int):
        """获取节点详情原始响应（Protocol 占位符）。

        AREDN 数据源不需要此方法，仅为满足 SourceClient Protocol 接口约束。
        AREDN 的节点详情已包含在 fetch_node_list() 返回的聚合快照中。

        Args:
            node_id: 节点 ID

        Returns:
            None（不支持）
        """
        return None

    async def close(self) -> None:
        if self.session:
            await self.session.close()
            self.session = None

    async def _request_json_with_retries(self) -> Optional[dict | list]:
        for attempt in range(self.network_config.max_retries):
            try:
                session = await self._get_session()
                async with session.get(self.source_config.online_json_url, proxy=self._proxy_url()) as response:
                    if response.status == 429:
                        logger.warning(
                            "aredn.online_snapshot: 抓取 out.json 触发速率限制，等待 %s 秒后重试",
                            self.network_config.cooldown_429,
                        )
                        await self._reset_session()
                        await asyncio.sleep(self.network_config.cooldown_429)
                        continue

                    if response.status != 200:
                        logger.error("aredn.online_snapshot: 抓取 out.json 失败，状态码=%s", response.status)
                        return None

                    return await response.json()
            except (aiohttp.ClientPayloadError, aiohttp.ContentTypeError, json.JSONDecodeError) as exc:
                logger.warning(
                    "aredn.online_snapshot: out.json 响应不完整或解析失败（第 %s/%s 次）: %s",
                    attempt + 1,
                    self.network_config.max_retries,
                    exc,
                )
            except Exception as exc:
                logger.error(
                    "aredn.online_snapshot: 抓取 out.json 异常（第 %s/%s 次）: %s",
                    attempt + 1,
                    self.network_config.max_retries,
                    exc,
                    exc_info=True,
                )

            if attempt < self.network_config.max_retries - 1:
                await asyncio.sleep(self.network_config.retry_backoff ** (attempt + 1))

        logger.error("aredn.online_snapshot: 抓取 out.json 失败，已达到最大重试次数")
        return None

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
