"""AllStarLink 在线节点数统计服务。"""

import logging
from datetime import datetime

from ....app.context import AppContext
from ....sources import build_source_components
from ..repositories.node_online_count_repository import NodeOnlineCountRepository
from ..models.domain import NodeOnlineCountSnapshot

logger = logging.getLogger(__name__)


class NodeOnlineCountService:
    """按小时抓取在线节点总数，并写入 ODS。"""

    def __init__(self, context: AppContext) -> None:
        self.source_components = build_source_components(
            context.settings.source_name,
            context.settings,
        )
        self.repository = NodeOnlineCountRepository(
            context.redis_client,
            context.relational_storage_manager,
        )

    async def scan_current_hour_if_needed(self) -> bool:
        """若当前小时未成功扫描过，则立即抓取并写库。"""
        now = datetime.now()
        current_hour = now.replace(minute=0, second=0, microsecond=0)
        hour_key = current_hour.strftime("%Y%m%d%H")
        last_scanned_hour = await self.repository.get_last_scanned_hour()

        # Redis 中保存最近一次成功写库的业务小时，用于重启后的补扫判断。
        if last_scanned_hour == hour_key:
            logger.info("node_online_count: 当前小时 %s 已执行，跳过", hour_key)
            return False

        payload = await self.source_components.client.fetch_online_count()
        if not payload:
            logger.warning("node_online_count: 在线节点总数接口返回为空")
            return False

        count = payload.get("rows")
        if not isinstance(count, int):
            logger.error("node_online_count: 在线节点总数字段 rows 非法: %r", count)
            return False

        snapshot = NodeOnlineCountSnapshot(
            count=count,
            timestamp=current_hour,
            hour_key=hour_key,
        )

        # 先写 MySQL，再写 Redis 标记，避免出现“已标记但未入库”。
        await self.repository.insert_snapshot(snapshot)
        await self.repository.save_last_scanned_hour(snapshot.hour_key)
        logger.info("node_online_count: 当前小时统计完成 hour=%s count=%s", snapshot.hour_key, snapshot.count)
        return True

    async def close(self) -> None:
        await self.source_components.client.close()
