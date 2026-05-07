"""`node_list_snapshot` task repository."""

import json
import logging
from dataclasses import asdict
from datetime import datetime
from typing import TYPE_CHECKING

from ..models.domain import NodeListSnapshot, NodeOnlineListItem

if TYPE_CHECKING:
    from ....database.clickhouse_manager import ClickHouseStorageManager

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

    def __init__(self, redis_client, mysql_manager, clickhouse_manager: "ClickHouseStorageManager | None" = None) -> None:
        self.redis_client = redis_client
        self.mysql_manager = mysql_manager
        self.clickhouse_manager = clickhouse_manager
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
        if not items:
            return

        rows = [
            [
                item.node_id, item.batch_no, item.callsign, item.frequency,
                item.tone, item.location, item.country, item.site_name,
                item.affiliation, item.connections,
                item.latitude if item.latitude is not None else 999.0,
                item.longitude if item.longitude is not None else 999.0,
                int(item.batch_no) if item.batch_no and item.batch_no.isdigit() else None,
            ]
            for item in items
        ]
        await self.clickhouse_manager.insert_rows(self.ODS_TABLE, rows, self.ODS_COLUMNS)

        logger.info(
            "node_list_snapshot: online_list written to ClickHouse batch_no=%s total=%s",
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

    async def batch_merge_dim_asl(self, updates: dict[int, dict]) -> None:
        """不预读、直接对整个 node_id 行做 MySQL UPSERT。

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
        await self.batch_merge_dim_asl(updates)

    async def upsert_online_list_stubs(self, items: list[NodeOnlineListItem]) -> None:
        """由 graph sync 调用：将拓扑中发现的关联节点以 stub 形式写入 online_list。"""
        if not items:
            return
        await self.insert_online_list(items)
