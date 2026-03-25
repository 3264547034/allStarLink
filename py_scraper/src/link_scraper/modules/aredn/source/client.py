"""AREDN 聚合接口客户端。"""

import logging
from typing import Optional

import aiohttp

from ....config.settings import ArednSourceConfig, NetworkRuntimeConfig
from ..models.payload import ArednWorldMapPayload

logger = logging.getLogger(__name__)


class ArednClient:
    """负责抓取 AREDN 世界地图聚合快照。"""

    def __init__(self, source_config: ArednSourceConfig, network_config: NetworkRuntimeConfig) -> None:
        self.source_config = source_config
        self.network_config = network_config
        self.session: Optional[aiohttp.ClientSession] = None

    async def fetch_node_list(self) -> Optional[ArednWorldMapPayload]:
        session = await self._get_session()
        logger.info("aredn.online_snapshot: 开始抓取 out.json")
        async with session.get(self.source_config.online_json_url) as response:
            if response.status != 200:
                logger.error("aredn.online_snapshot: 抓取 out.json 失败，状态码=%s", response.status)
                return None
            payload = ArednWorldMapPayload.from_dict(await response.json())
            logger.info("aredn.online_snapshot: 抓取 out.json 成功，节点数=%s", len(payload.nodes))
            return payload

    async def fetch_node_online_map(self):
        return None

    async def fetch_node_detail(self, node_id: int):
        return None

    async def close(self) -> None:
        if self.session:
            await self.session.close()
            self.session = None

    async def _get_session(self) -> aiohttp.ClientSession:
        if not self.session:
            timeout = aiohttp.ClientTimeout(total=self.source_config.request_timeout_seconds)
            self.session = aiohttp.ClientSession(timeout=timeout)
        return self.session
