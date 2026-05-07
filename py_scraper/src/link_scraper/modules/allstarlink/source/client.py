"""AllStarLink 数据源 HTTP 客户端。"""

import asyncio
import json
import logging
from typing import Optional

import aiohttp

from ....config.settings import AllStarLinkSourceConfig, NetworkRuntimeConfig
from ....utils.proxy import resolve_proxy_url
from ..models.payload import AslNodeDetailsPayload, AslNodeOnlineListPayload
from .exceptions import NodeForbiddenException, NodeNotFoundException

logger = logging.getLogger(__name__)


class AllStarLinkClient:
    """封装 AllStarLink 接口请求和基础重试逻辑。"""

    def __init__(
        self,
        source_config: AllStarLinkSourceConfig,
        network_config: NetworkRuntimeConfig,
    ) -> None:
        self.source_config = source_config
        self.network_config = network_config
        self.session: Optional[aiohttp.ClientSession] = None

    async def fetch_node_list(self) -> Optional[AslNodeOnlineListPayload]:
        """抓取在线节点列表，并转换成 payload 模型。"""
        payload = await self._request_json_with_retries(
            "post",
            self.source_config.node_online_list_url,
            request_name="节点列表",
        )
        if not isinstance(payload, dict):
            return None
        return AslNodeOnlineListPayload.from_dict(payload)

    async def fetch_node_online_map(self) -> Optional[str]:
        """抓取在线节点地图原始文本。"""
        session = await self._get_session()
        async with session.get(self.source_config.asl_node_online_map_url, proxy=self._proxy_url()) as response:
            if response.status != 200:
                logger.error("获取在线节点地图失败，状态码: %s", response.status)
                return None
            return await response.text()

    async def fetch_online_count(self) -> Optional[dict]:
        """抓取当前在线节点总数接口。"""
        payload = await self._request_json_with_retries(
            "get",
            self.source_config.asl_online_count_url,
            request_name="在线节点总数",
        )
        if not isinstance(payload, dict):
            logger.error("在线节点总数接口返回结构异常: %s", type(payload).__name__)
            return None
        return payload

    async def fetch_node_detail(self, node_id: int) -> Optional[AslNodeDetailsPayload]:
        """抓取单个节点详情，遇到限流时按共享网络配置退避重试。

        Args:
            node_id: 节点 ID

        Returns:
            节点详情 payload，失败时返回 None

        Raises:
            NodeNotFoundException: 节点不存在（HTTP 404）
            NodeForbiddenException: 节点访问被禁止（HTTP 403）
        """
        url = f"{self.source_config.node_details_url}/{node_id}"
        for attempt in range(self.network_config.max_retries):
            session = await self._get_session()
            try:
                async with session.get(url, proxy=self._proxy_url()) as response:
                    # 1. 处理速率限制，内部重试
                    if response.status == 429:
                        logger.warning(
                            "触发速率限制，等待 %s 秒后重试",
                            self.network_config.cooldown_429,
                        )
                        await self._reset_session()
                        await asyncio.sleep(self.network_config.cooldown_429)
                        continue

                    # 2. 404 节点不存在，抛出异常不重试
                    if response.status == 404:
                        raise NodeNotFoundException(node_id)

                    # 3. 403 访问被禁止，抛出异常不重试
                    if response.status == 403:
                        raise NodeForbiddenException(node_id)

                    # 4. 其他非 200 状态码，返回 None
                    if response.status != 200:
                        logger.warning("获取节点 %s 详情失败，状态码: %s", node_id, response.status)
                        return None

                    return AslNodeDetailsPayload.from_dict(await response.json())

            # 5. 404/403 异常直接向上抛出，不重试
            except (NodeNotFoundException, NodeForbiddenException):
                raise

            # 6. 其他异常按重试策略处理
            except Exception as exc:
                logger.error(
                    "获取节点 %s 详情异常（第 %s/%s 次）: %s",
                    node_id,
                    attempt + 1,
                    self.network_config.max_retries,
                    exc,
                    exc_info=True,
                )
                if attempt < self.network_config.max_retries - 1:
                    await asyncio.sleep(self.network_config.retry_backoff ** (attempt + 1))

        logger.error("获取节点 %s 详情失败，已达到最大重试次数", node_id)
        return None

    async def close(self) -> None:
        """关闭共享会话，避免连接泄漏。"""
        if self.session:
            await self.session.close()
            self.session = None

    async def _request_json_with_retries(
        self,
        method: str,
        url: str,
        request_name: str,
    ) -> Optional[dict | list]:
        for attempt in range(self.network_config.max_retries):
            session = await self._get_session()
            request = getattr(session, method)
            try:
                async with request(url, proxy=self._proxy_url()) as response:
                    if response.status == 429:
                        logger.warning(
                            "获取%s触发速率限制，等待 %s 秒后重试",
                            request_name,
                            self.network_config.cooldown_429,
                        )
                        await self._reset_session()
                        await asyncio.sleep(self.network_config.cooldown_429)
                        continue

                    if response.status != 200:
                        logger.error("获取%s失败，状态码: %s", request_name, response.status)
                        return None

                    return await response.json()
            except (aiohttp.ClientPayloadError, aiohttp.ContentTypeError, json.JSONDecodeError) as exc:
                logger.warning(
                    "获取%s响应不完整或解析失败（第 %s/%s 次）: %s",
                    request_name,
                    attempt + 1,
                    self.network_config.max_retries,
                    exc,
                )
            except Exception as exc:
                logger.error(
                    "获取%s异常（第 %s/%s 次）: %s",
                    request_name,
                    attempt + 1,
                    self.network_config.max_retries,
                    exc,
                    exc_info=True,
                )

            if attempt < self.network_config.max_retries - 1:
                await asyncio.sleep(self.network_config.retry_backoff ** (attempt + 1))

        logger.error("获取%s失败，已达到最大重试次数", request_name)
        return None

    async def _get_session(self) -> aiohttp.ClientSession:
        """懒初始化 aiohttp 会话，供同一轮任务复用。"""
        if not self.session:
            self.session = aiohttp.ClientSession()
        return self.session

    async def _reset_session(self) -> None:
        if self.session:
            await self.session.close()
            self.session = None

    def _proxy_url(self) -> str | None:
        return resolve_proxy_url(self.network_config)
