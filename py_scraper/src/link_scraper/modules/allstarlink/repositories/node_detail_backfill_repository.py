"""`node_detail_backfill` 任务的数据访问实现。"""

import json
import logging
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta

from ..mappers import DimNodeMapper
from ..repositories.node_topology_repository import NodeTopologyDimNodeRepository

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class NodeDetailBackfillSummary:
    """节点详情补全任务的最近一轮摘要。"""

    started_at: datetime
    finished_at: datetime
    total_nodes: int
    success_count: int
    failed_count: int


class NodeDetailBackfillRepository:
    """封装 backfill 任务所需的 MySQL 与 Redis 访问。"""

    NEXT_START_KEY = "allstarlink:node_detail_backfill:next_start_at"
    LAST_SUMMARY_KEY = "allstarlink:node_detail_backfill:last_summary"

    def __init__(self, redis_client, mysql_manager) -> None:
        self.redis_client = redis_client
        self.mysql_manager = mysql_manager
        self.dim_node_repository = NodeTopologyDimNodeRepository(mysql_manager)

    async def list_stale_node_ids(self, stale_after_hours: int) -> list[int]:
        """查询超过指定时间未更新详情的节点。

        使用 last_info_sync_time 判断节点详情是否过期：
        - last_info_sync_time 记录节点详情最后一次同步时间
        - 与 last_seen（最后在线时间）和 update_time（记录更新时间）区分
        - 只有详情任务成功时才会更新 last_info_sync_time
        """

        rows = await self.mysql_manager.execute_query(
            """SELECT node_id
               FROM dim_asl_node_detail
               WHERE last_info_sync_time IS NULL
                  OR last_info_sync_time < NOW() - INTERVAL :hours HOUR
               ORDER BY last_info_sync_time ASC, node_id ASC""",
            {"hours": stale_after_hours},
        ) or []
        return [int(row["node_id"]) for row in rows if row.get("node_id") is not None]

    async def update_primary_node(self, bundle) -> None:
        """仅更新当前主节点的 DIM 数据。"""

        await self.dim_node_repository.update_node(DimNodeMapper.map_node(bundle.primary_node))

    async def get_next_start_at(self) -> datetime | None:
        """读取下一轮启动时间。"""

        raw = await self.redis_client.get(self.NEXT_START_KEY)
        if not raw:
            return None

        try:
            return datetime.fromisoformat(str(raw))
        except (TypeError, ValueError):
            logger.warning("node_detail_backfill: next_start_at 解析失败 raw=%s", raw)
            return None

    async def set_next_start_at(self, next_start_at: datetime) -> None:
        """写入下一轮启动时间。"""

        await self.redis_client.set(self.NEXT_START_KEY, next_start_at.isoformat())

    async def save_last_summary(self, summary: NodeDetailBackfillSummary) -> None:
        """保存最近一轮执行摘要。"""

        payload = asdict(summary)
        payload["started_at"] = summary.started_at.isoformat()
        payload["finished_at"] = summary.finished_at.isoformat()
        await self.redis_client.set(
            self.LAST_SUMMARY_KEY,
            json.dumps(payload, ensure_ascii=True),
        )
