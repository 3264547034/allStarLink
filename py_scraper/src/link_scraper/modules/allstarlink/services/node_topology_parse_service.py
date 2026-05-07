"""`node_topology` 任务的解析服务。"""

import logging
from typing import Dict, Optional

from ....sources import SourceMapper
from ....utils import GeoEnricher
from ..models.domain import CanonicalNodeBundle

logger = logging.getLogger(__name__)


class NodeTopologyParseService:
    """负责把节点详情 payload 转成任务领域对象。"""

    def __init__(self, source_mapper: SourceMapper, geo_enricher: GeoEnricher | None = None) -> None:
        self.source_mapper = source_mapper
        self.geo_enricher = geo_enricher

    async def parse_node_detail(
        self,
        payload: Dict,
        batch_no: Optional[str],
    ) -> Optional[CanonicalNodeBundle]:
        logger.debug("node_topology: 开始解析节点详情，batch_no=%s", batch_no)
        bundle = self.source_mapper.map_node_detail(payload, batch_no)
        if bundle is None:
            logger.warning("node_topology: 节点详情解析失败")
            return None

        if self.geo_enricher and bundle.primary_node:
            await self._enrich_node(bundle.primary_node)

        return bundle

    async def _enrich_node(self, node) -> None:
        """对单个节点进行地理增强。"""
        if not node.lat or not node.lon:
            return

        candidates = [{"latitude": node.lat, "longitude": node.lon}]
        enriched = await self.geo_enricher.enrich_nodes(candidates)

        if enriched:
            geo = enriched[0]
            node.country = geo.get("geo_country_code", "") or node.country
            node.continent = geo.get("continent", "") or node.continent
            node.city = geo.get("city", "") or node.city
            logger.debug(
                "node_topology: 节点地理增强完成 node_id=%s country=%s continent=%s city=%s",
                node.node_id,
                node.country,
                node.continent,
                node.city,
            )
