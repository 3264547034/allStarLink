"""`node_list_snapshot` task repository."""

import json
import logging
from dataclasses import asdict
from datetime import datetime
from typing import TYPE_CHECKING

from ..models.domain import NodeListSnapshot, NodeOnlineListItem

if TYPE_CHECKING:
    from ....database.mysql_manager import RelationalStorageManager

logger = logging.getLogger(__name__)

# dim_asl_node_detail MySQL UPSERT 列（不含 last_info_sync_time、create_time、update_time）
DIM_ASL_MYSQL_COLUMNS = [
    "node_id", "node_type", "callsign", "frequency", "tone", "owner",
    "affiliation", "site_name", "features", "affiliation_type",
    "country", "continent", "is_active", "last_seen", "node_rank",
    "mobility_type", "first_seen_at", "latitude", "longitude",
    "location_desc", "is_mobile", "app_version", "is_bridge",
    "access_webtransceiver", "ip_address", "timezone_offset", "is_nnx",
    "hardware_type", "total_keyups", "history_total_keyups",
    "total_tx_time", "history_tx_time", "avg_talk_length",
    "access_telephoneportal", "access_functionlist",
    "access_reverseautopatch", "seqno", "timeout", "apprptuptime",
    "totalexecdcommands", "max_uptime", "current_link_count", "city",
]

# dim_asl_node_detail UPSERT SQL
_DIM_UPSERT_COLS = ", ".join(DIM_ASL_MYSQL_COLUMNS)
_DIM_UPSERT_PLACEHOLDERS = ", ".join(f":{col}" for col in DIM_ASL_MYSQL_COLUMNS)
_DIM_UPSERT_SQL = (
    f"INSERT INTO dim_asl_node_detail ({_DIM_UPSERT_COLS}) "
    f"VALUES ({_DIM_UPSERT_PLACEHOLDERS}) "
    f"ON DUPLICATE KEY UPDATE "
    + ", ".join(f"{col}=VALUES({col})" for col in DIM_ASL_MYSQL_COLUMNS)
)


class NodeListSnapshotRepository:
    """Persists node list snapshot summary and MySQL side effects."""

    BATCH_SIZE = 500

    # MySQL ods_asl_node_online_list 列（省略 id 自增、create_time/update_time 自动）
    ODS_COLUMNS = [
        "node_id", "batch_no", "callsign", "frequency", "tone",
        "location", "country", "site_name", "affiliation", "connections",
        "latitude", "longitude", "dt",
    ]
    ODS_TABLE = "ods_asl_node_online_list"

    def __init__(self, redis_client, mysql_manager) -> None:
        self.redis_client = redis_client
        self.mysql_manager = mysql_manager
        self.snapshot_key = "allstarlink:node_list_snapshot:last_summary"

    async def save(self, snapshot: NodeListSnapshot) -> None:
        payload = asdict(snapshot)
        payload["captured_at"] = snapshot.captured_at.isoformat()
        await self.redis_client.set(self.snapshot_key, json.dumps(payload, ensure_ascii=True))

    async def get_last_summary(self) -> NodeListSnapshot | None:
        raw = await self.redis_client.get(self.snapshot_key)
        if not raw:
            return None
        try:
            payload = json.loads(raw)
        except (TypeError, ValueError, json.JSONDecodeError):
            logger.warning("node_list_snapshot: Redis latest summary decode failed")
            return None

        captured_at_raw = payload.get("captured_at")
        try:
            captured_at = datetime.fromisoformat(captured_at_raw) if captured_at_raw else None
        except (TypeError, ValueError):
            captured_at = None

        if captured_at is None:
            return None

        return NodeListSnapshot(
            source_name=str(payload.get("source_name", "allstarlink") or "allstarlink"),
            batch_no=str(payload.get("batch_no", "") or ""),
            status=str(payload.get("status", "") or ""),
            captured_at=captured_at,
            node_count=int(payload.get("node_count", 0) or 0),
            connected_node_count=int(payload.get("connected_node_count", 0) or 0),
        )

    async def update_status(self, batch_no: str, status: str) -> NodeListSnapshot | None:
        summary = await self.get_last_summary()
        if not summary or summary.batch_no != batch_no:
            return None

        updated = NodeListSnapshot(
            source_name=summary.source_name,
            batch_no=summary.batch_no,
            status=status,
            captured_at=summary.captured_at,
            node_count=summary.node_count,
            connected_node_count=summary.connected_node_count,
        )
        await self.save(updated)
        return updated

    # ── online_list ───────────────────────────────────────────────

    async def insert_online_list(self, items: list[NodeOnlineListItem]) -> None:
        """批量写入在线列表到 MySQL"""
        if not items:
            return

        params_list = [
            {
                "node_id": item.node_id,
                "batch_no": item.batch_no,
                "callsign": item.callsign,
                "frequency": item.frequency,
                "tone": item.tone,
                "location": item.location,
                "country": item.country,
                "site_name": item.site_name,
                "affiliation": item.affiliation,
                "connections": item.connections,
                "latitude": item.latitude if item.latitude is not None else 999.0,
                "longitude": item.longitude if item.longitude is not None else 999.0,
                "dt": int(item.batch_no) if item.batch_no and str(item.batch_no).isdigit() else None,
            }
            for item in items
        ]

        sql = f"""
            INSERT INTO {self.ODS_TABLE}
            ({", ".join(self.ODS_COLUMNS)})
            VALUES
            ({", ".join(f":{col}" for col in self.ODS_COLUMNS)})
        """

        for i in range(0, len(params_list), self.BATCH_SIZE):
            batch = params_list[i:i + self.BATCH_SIZE]
            await self.mysql_manager.execute_many(sql, batch)

        logger.info(
            "node_list_snapshot: online_list written to MySQL batch_no=%s total=%s",
            items[0].batch_no,
            len(items),
        )

    # ── dim geo ───────────────────────────────────────────────────

    async def get_dim_nodes_geo_map(self, items: list[NodeOnlineListItem]) -> dict[int, dict]:
        """Bulk fetch current geo fields from dim_asl_node_detail (MySQL 查询)."""

        if not items:
            return {}

        node_ids = sorted({int(item.node_id) for item in items})
        # SQLite-esque :param doesn't work for IN lists; build placeholders dynamically
        placeholders = ", ".join(f":nid_{i}" for i in range(len(node_ids)))
        params = {f"nid_{i}": nid for i, nid in enumerate(node_ids)}
        rows = await self.mysql_manager.execute_query(
            f"""SELECT node_id, latitude, longitude, country, continent, city
                FROM dim_asl_node_detail
                WHERE node_id IN ({placeholders})""",
            params,
        ) or []
        result = {
            int(row["node_id"]): {
                "latitude": row.get("latitude"),
                "longitude": row.get("longitude"),
                "country": row.get("country"),
                "continent": row.get("continent"),
                "city": row.get("city"),
            }
            for row in rows
        }
        logger.info(
            "node_list_snapshot: dim_asl_node_detail geo queried online_nodes=%s matched=%s",
            len(node_ids),
            len(result),
        )
        return result

    # ── dim merge/upsert ──────────────────────────────────────────

    async def batch_upsert_online_list_nodes(
        self,
        items: list[NodeOnlineListItem],
        last_seen: datetime,
    ) -> None:
        """/* 从 online_list 批量 upsert 节点到 dim_asl_node_detail

        策略：
        - INSERT（新节点）：插入 online_list 的所有字段
        - UPDATE（已存在节点）：只更新连接状态字段，避免覆盖 detail 接口的完整数据

        Args:
            items: online_list 节点列表
            last_seen: 最后在线时间
        */"""
        if not items:
            return

        # /* 1. 构建 SQL：INSERT 包含所有字段，UPDATE 只更新连接状态 */
        sql = """
            INSERT INTO dim_asl_node_detail
                (node_id, node_type, callsign, frequency, tone, site_name, affiliation,
                 latitude, longitude, country, continent, city, location_desc,
                 current_link_count, last_seen, is_active)
            VALUES
                (:node_id, :node_type, :callsign, :frequency, :tone, :site_name, :affiliation,
                 :latitude, :longitude, :country, :continent, :city, :location_desc,
                 :current_link_count, :last_seen, :is_active)
            ON DUPLICATE KEY UPDATE
                current_link_count = VALUES(current_link_count),
                last_seen = VALUES(last_seen),
                is_active = VALUES(is_active)
        """

        params_list = []
        for item in items:
            params = {
                "node_id": int(item.node_id),
                "node_type": "allstarlink",
                "callsign": item.callsign if item.callsign else None,
                "frequency": item.frequency if item.frequency else None,
                "tone": item.tone if item.tone else None,
                "site_name": item.site_name if item.site_name else None,
                "affiliation": item.affiliation if item.affiliation else None,
                "latitude": item.latitude,
                "longitude": item.longitude,
                "country": self._empty_to_none(item.geo_country_code) or self._empty_to_none(item.country),
                "continent": self._empty_to_none(item.continent),
                "city": self._empty_to_none(item.city),
                "location_desc": item.location if item.location else None,
                "current_link_count": int(item.connections or 0),
                "last_seen": last_seen,
                "is_active": 1,
            }
            params_list.append(params)

        # /* 2. 批量执行 */
        for i in range(0, len(params_list), self.BATCH_SIZE):
            batch = params_list[i:i + self.BATCH_SIZE]
            await self.mysql_manager.execute_many(sql, batch)

        logger.info(
            "node_list_snapshot: dim_asl_node_detail upsert from online_list total=%s",
            len(params_list),
        )

    async def mark_nodes_offline_except(self, online_node_ids: list[int]) -> None:
        """将不在本轮在线列表中的活跃节点标记为离线。"""
        if not online_node_ids:
            return

        placeholders = ", ".join(f":nid_{i}" for i in range(len(online_node_ids)))
        params = {f"nid_{i}": node_id for i, node_id in enumerate(online_node_ids)}
        sql = f"""
            UPDATE dim_asl_node_detail
            SET is_active = 0,
                current_link_count = 0
            WHERE node_type = 'allstarlink'
              AND is_active = 1
              AND node_id NOT IN ({placeholders})
        """
        await self.mysql_manager.execute_statement(sql, params)
        logger.info(
            "node_list_snapshot: dim_asl_node_detail offline marked online_nodes=%s",
            len(online_node_ids),
        )
        return

    async def batch_update_link_status_only(self, updates: dict[int, dict]) -> None:
        """/* 只更新连接状态字段，不覆盖其他字段 */

        Args:
            updates: {node_id: {current_link_count, last_seen, is_active}}
        """
        if not updates:
            return

        # /* 1. 构建部分更新 SQL */
        sql = """
            INSERT INTO dim_asl_node_detail
                (node_id, node_type, current_link_count, last_seen, is_active)
            VALUES
                (:node_id, :node_type, :current_link_count, :last_seen, :is_active)
            ON DUPLICATE KEY UPDATE
                current_link_count = VALUES(current_link_count),
                last_seen = VALUES(last_seen),
                is_active = VALUES(is_active)
        """

        params_list = []
        for node_id, field_updates in updates.items():
            params = {
                "node_id": node_id,
                "node_type": "allstarlink",
                "current_link_count": field_updates.get("current_link_count", 0),
                "last_seen": field_updates.get("last_seen"),
                "is_active": field_updates.get("is_active", 1),
            }
            params_list.append(params)

        # /* 2. 批量执行 */
        for i in range(0, len(params_list), self.BATCH_SIZE):
            batch = params_list[i:i + self.BATCH_SIZE]
            await self.mysql_manager.execute_many(sql, batch)

        logger.info(
            "node_list_snapshot: dim_asl_node_detail link_status updated total=%s",
            len(params_list),
        )

    async def batch_update_geo_only(self, updates: dict[int, dict]) -> None:
        """/* 只更新地理字段，不覆盖其他字段 */

        Args:
            updates: {node_id: {latitude, longitude, country, continent, city}}
        """
        if not updates:
            return

        # /* 1. 构建部分更新 SQL */
        sql = """
            INSERT INTO dim_asl_node_detail
                (node_id, node_type, latitude, longitude, country, continent, city)
            VALUES
                (:node_id, :node_type, :latitude, :longitude, :country, :continent, :city)
            ON DUPLICATE KEY UPDATE
                latitude = VALUES(latitude),
                longitude = VALUES(longitude),
                country = VALUES(country),
                continent = VALUES(continent),
                city = VALUES(city)
        """

        params_list = []
        for node_id, field_updates in updates.items():
            params = {
                "node_id": node_id,
                "node_type": "allstarlink",
                "latitude": field_updates.get("latitude"),
                "longitude": field_updates.get("longitude"),
                "country": self._empty_to_none(field_updates.get("country")),
                "continent": self._empty_to_none(field_updates.get("continent")),
                "city": self._empty_to_none(field_updates.get("city")),
            }
            params_list.append(params)

        # /* 2. 批量执行 */
        for i in range(0, len(params_list), self.BATCH_SIZE):
            batch = params_list[i:i + self.BATCH_SIZE]
            await self.mysql_manager.execute_many(sql, batch)

        logger.info(
            "node_list_snapshot: dim_asl_node_detail geo updated total=%s",
            len(params_list),
        )

    async def batch_merge_dim_asl(self, updates: dict[int, dict]) -> None:
        """不预读、直接对整个 node_id 行做 MySQL UPSERT。

        ⚠️ 已废弃：此方法会覆盖所有字段为 NULL，请使用专门的部分更新方法：
        - batch_update_link_status_only() - 只更新连接状态
        - batch_update_geo_only() - 只更新地理字段

        Args:
            updates: {node_id: {field: value, ...}} 部分字段更新字典。
        """
        if not updates:
            return

        params_list = []
        for node_id, field_updates in updates.items():
            params = {"node_id": node_id, "node_type": "allstarlink"}
            # 只保留 DIM_ASL_MYSQL_COLUMNS 中的字段，避免传入未定义的列
            for col in DIM_ASL_MYSQL_COLUMNS:
                if col in ("node_id", "node_type"):
                    continue
                params[col] = field_updates.get(col)
            params_list.append(params)

        for i in range(0, len(params_list), self.BATCH_SIZE):
            batch = params_list[i:i + self.BATCH_SIZE]
            await self.mysql_manager.execute_many(_DIM_UPSERT_SQL, batch)

        logger.info(
            "node_list_snapshot: dim_asl_node_detail upsert total=%s",
            len(params_list),
        )

    async def update_dim_nodes_geo(self, items: list[NodeOnlineListItem]) -> None:
        """/* 更新节点地理信息（只更新地理字段） */"""
        updates = {
            int(item.node_id): {
                "latitude": item.latitude,
                "longitude": item.longitude,
                "country": item.geo_country_code,
                "continent": item.continent,
                "city": item.city,
            }
            for item in items
        }
        await self.batch_update_geo_only(updates)

    @staticmethod
    def _empty_to_none(value):
        """将空白文本归一化为 None。"""
        if value is None:
            return None
        if isinstance(value, str) and not value.strip():
            return None
        return value

    async def upsert_online_list_stubs(self, items: list[NodeOnlineListItem]) -> None:
        """由 graph sync 调用：将拓扑中发现的关联节点以 stub 形式写入 online_list。"""
        if not items:
            return
        await self.insert_online_list(items)
