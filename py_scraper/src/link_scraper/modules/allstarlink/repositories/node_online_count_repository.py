"""`node_online_count` 任务的数据访问实现。"""

from datetime import datetime
from typing import TYPE_CHECKING

from ..models.domain import NodeOnlineCountSnapshot

if TYPE_CHECKING:
    from ....database.clickhouse_manager import ClickHouseStorageManager


class NodeOnlineCountRepository:
    """负责在线节点数任务的 Redis 幂等标记和 ClickHouse 写入。"""

    TABLE = "ods_asl_node_online_count"
    COLUMNS = ["count", "timestamp"]

    def __init__(self, redis_client, clickhouse_manager: "ClickHouseStorageManager") -> None:
        self.redis_client = redis_client
        self.clickhouse_manager = clickhouse_manager
        self.last_scanned_hour_key = "asl_node_online_count_key"

    async def get_last_scanned_hour(self) -> str | None:
        value = await self.redis_client.get(self.last_scanned_hour_key)
        if value is None:
            return None
        return str(value)

    async def save_last_scanned_hour(self, hour_key: str) -> None:
        await self.redis_client.set(self.last_scanned_hour_key, hour_key)

    async def insert_snapshot(self, snapshot: NodeOnlineCountSnapshot) -> None:
        await self.clickhouse_manager.insert_rows(
            self.TABLE,
            [[snapshot.count, snapshot.timestamp]],
            self.COLUMNS,
        )
