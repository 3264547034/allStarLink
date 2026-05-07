"""`node_online_count` 任务的数据访问实现。"""

from datetime import datetime
from typing import TYPE_CHECKING

from ..models.domain import NodeOnlineCountSnapshot

if TYPE_CHECKING:
    from ....database.mysql_manager import MySQLStorageManager


class NodeOnlineCountRepository:
    """负责在线节点数任务的 Redis 幂等标记和 MySQL ODS 写入。"""

    TABLE = "ods_asl_node_online_count"
    INSERT_SQL = """
        INSERT INTO ods_asl_node_online_count (count, timestamp)
        VALUES (:count, :timestamp)
        ON DUPLICATE KEY UPDATE
            count = VALUES(count)
    """

    def __init__(self, redis_client, mysql_manager: "MySQLStorageManager") -> None:
        self.redis_client = redis_client
        self.mysql_manager = mysql_manager
        self.last_scanned_hour_key = "asl_node_online_count_key"

    async def get_last_scanned_hour(self) -> str | None:
        value = await self.redis_client.get(self.last_scanned_hour_key)
        if value is None:
            return None
        return str(value)

    async def save_last_scanned_hour(self, hour_key: str) -> None:
        await self.redis_client.set(self.last_scanned_hour_key, hour_key)

    async def insert_snapshot(self, snapshot: NodeOnlineCountSnapshot) -> None:
        params = {
            "count": snapshot.count,
            "timestamp": snapshot.timestamp,
        }
        await self.mysql_manager.execute_many(self.INSERT_SQL, [params])
