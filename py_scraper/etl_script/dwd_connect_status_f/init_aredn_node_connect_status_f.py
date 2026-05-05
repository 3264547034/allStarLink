"""初始化 AREDN 节点连接状态事实表。"""

import argparse
import asyncio
import json
import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Any


# 兼容从仓库根目录或 py_scraper 目录直接执行脚本。
CURRENT_FILE = Path(__file__).resolve()
PY_SCRAPER_ROOT = CURRENT_FILE.parents[2]
SRC_ROOT = PY_SCRAPER_ROOT / "src"
ETL_ROOT = PY_SCRAPER_ROOT / "etl_script"
ONLINE_STATUS_ETL_ROOT = ETL_ROOT / "dwd_online_status_f"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))
if str(ONLINE_STATUS_ETL_ROOT) not in sys.path:
    sys.path.insert(0, str(ONLINE_STATUS_ETL_ROOT))

from link_scraper.config.settings import Settings
from link_scraper.database.mysql_manager import RelationalStorageManager

from init_aredn_node_online_status_f import (
    INSERT_BATCH_SIZE,
    batch_no_to_utc_datetime,
    normalize_batch_no_arg,
)


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="从 ODS 初始化 dwd_aredn_node_connect_status_f")
    parser.add_argument(
        "--truncate",
        action="store_true",
        help="初始化前先清空目标表",
    )
    parser.add_argument(
        "--start-batch-no",
        type=str,
        default=None,
        help="仅处理大于等于该批次号的数据",
    )
    parser.add_argument(
        "--end-batch-no",
        type=str,
        default=None,
        help="仅处理小于等于该批次号的数据",
    )
    return parser.parse_args()


def _normalize_text(value: Any) -> str:
    return str(value or "").strip()


def _edge_key(src: str, dst: str, link_type: str) -> tuple[str, str, str]:
    return src, dst, link_type


def parse_connection_info(connection_info: Any, row_callsign: str | None) -> dict[tuple[str, str, str], dict[str, str | None]]:
    """将 connection_info 解析为当前批次的有向边集合。"""

    if connection_info in (None, ""):
        return {}

    if isinstance(connection_info, str):
        try:
            connection_info = json.loads(connection_info)
        except json.JSONDecodeError:
            return {}

    if not isinstance(connection_info, dict):
        return {}

    subject_id = _normalize_text(connection_info.get("subject_id"))
    relations = connection_info.get("relations")
    if not subject_id or not isinstance(relations, list):
        return {}

    edges: dict[tuple[str, str, str], dict[str, str | None]] = {}
    for relation in relations:
        if not isinstance(relation, dict):
            continue

        src = _normalize_text(relation.get("source_id")) or subject_id
        dst = _normalize_text(relation.get("target_id"))
        link_type = _normalize_text(relation.get("link_type"))
        if not src or not dst:
            continue

        key = _edge_key(src, dst, link_type)
        edges[key] = {
            "src": src,
            "src_callsign": row_callsign,
            "dst": dst,
            "link_type": link_type or None,
        }
    return edges


async def load_target_count(mysql_manager: RelationalStorageManager) -> int:
    rows = await mysql_manager.execute_query(
        "SELECT COUNT(1) AS cnt FROM dwd_aredn_node_connect_status_f"
    )
    return int((rows or [{"cnt": 0}])[0]["cnt"] or 0)


async def truncate_target(mysql_manager: RelationalStorageManager) -> None:
    await mysql_manager.execute_statement("TRUNCATE TABLE dwd_aredn_node_connect_status_f")


async def load_batch_list(
    mysql_manager: RelationalStorageManager,
    start_batch_no: str | None,
    end_batch_no: str | None,
) -> list[int]:
    rows = await mysql_manager.execute_query(
        """
        SELECT DISTINCT batch_no
        FROM ods_aredn_node_online_details
        WHERE batch_no IS NOT NULL
          AND (:start_batch_no IS NULL OR CAST(batch_no AS CHAR) >= :start_batch_no)
          AND (:end_batch_no IS NULL OR CAST(batch_no AS CHAR) <= :end_batch_no)
        ORDER BY batch_no
        """,
        {
            "start_batch_no": start_batch_no,
            "end_batch_no": end_batch_no,
        },
    )
    return [int(row["batch_no"]) for row in (rows or []) if row.get("batch_no") is not None]


async def load_batch_edges(
    mysql_manager: RelationalStorageManager,
    batch_no: int,
) -> dict[tuple[str, str, str], dict[str, str | None]]:
    rows = await mysql_manager.execute_query(
        """
        SELECT callsign, connection_info
        FROM ods_aredn_node_online_details
        WHERE batch_no = :batch_no
        """,
        {"batch_no": batch_no},
    )

    batch_edges: dict[tuple[str, str, str], dict[str, str | None]] = {}
    for row in rows or []:
        connection_edges = parse_connection_info(row.get("connection_info"), row.get("callsign"))
        batch_edges.update(connection_edges)
    return batch_edges


async def insert_events(
    mysql_manager: RelationalStorageManager,
    events: list[dict[str, Any]],
) -> None:
    if not events:
        return

    await mysql_manager.execute_many(
        """
        INSERT INTO dwd_aredn_node_connect_status_f
        (`src`, `src_callsign`, `dst`, `link_type`, `event_type`, `duration`, `batch_no`, `dt`)
        VALUES
        (:src, :src_callsign, :dst, :link_type, :event_type, :duration, :batch_no, :dt)
        """,
        events,
    )


async def build_connect_status_facts(
    mysql_manager: RelationalStorageManager,
    batch_nos: list[int],
) -> tuple[int, int]:
    pending_events: list[dict[str, Any]] = []
    prev_edges: dict[tuple[str, str, str], dict[str, str | None]] = {}
    connected_started_at: dict[tuple[str, str, str], datetime] = {}
    last_disconnected_at: dict[tuple[str, str, str], datetime] = {}
    inserted_count = 0

    for index, batch_no in enumerate(batch_nos, start=1):
        current_dt = batch_no_to_utc_datetime(batch_no)
        current_edges = await load_batch_edges(mysql_manager, batch_no)
        current_keys = set(current_edges.keys())
        prev_keys = set(prev_edges.keys())

        # 1. 当前批次新增出现的有向边，记为建立连接事件。
        for edge_key in sorted(current_keys - prev_keys):
            edge = current_edges[edge_key]
            disconnected_duration = 0
            if edge_key in last_disconnected_at:
                disconnected_duration = max(
                    0,
                    int((current_dt - last_disconnected_at[edge_key]).total_seconds()),
                )

            pending_events.append(
                {
                    "src": edge["src"],
                    "src_callsign": edge["src_callsign"],
                    "dst": edge["dst"],
                    "link_type": edge["link_type"],
                    "event_type": 1,
                    "duration": disconnected_duration,
                    "batch_no": batch_no,
                    "dt": current_dt,
                }
            )
            connected_started_at[edge_key] = current_dt
            last_disconnected_at.pop(edge_key, None)

        # 2. 当前批次消失的有向边，记为断开连接事件。
        for edge_key in sorted(prev_keys - current_keys):
            edge = prev_edges[edge_key]
            connected_at = connected_started_at.get(edge_key)
            connected_duration = 0
            if connected_at is not None:
                connected_duration = max(0, int((current_dt - connected_at).total_seconds()))

            pending_events.append(
                {
                    "src": edge["src"],
                    "src_callsign": edge["src_callsign"],
                    "dst": edge["dst"],
                    "link_type": edge["link_type"],
                    "event_type": 0,
                    "duration": connected_duration,
                    "batch_no": batch_no,
                    "dt": current_dt,
                }
            )
            last_disconnected_at[edge_key] = current_dt
            connected_started_at.pop(edge_key, None)

        if len(pending_events) >= INSERT_BATCH_SIZE:
            await insert_events(mysql_manager, pending_events)
            inserted_count += len(pending_events)
            logger.info(
                "已写入连接状态事实 %s 条，当前处理批次 %s/%s",
                inserted_count,
                index,
                len(batch_nos),
            )
            pending_events = []

        prev_edges = current_edges

    if pending_events:
        await insert_events(mysql_manager, pending_events)
        inserted_count += len(pending_events)

    return inserted_count, len(batch_nos)


async def main() -> None:
    args = parse_args()
    start_batch_no = normalize_batch_no_arg(args.start_batch_no)
    end_batch_no = normalize_batch_no_arg(args.end_batch_no)
    settings = Settings.load()
    mysql_manager = RelationalStorageManager(
        host=settings.mysql.host,
        user=settings.mysql.user,
        password=settings.mysql.password,
        database=settings.mysql.database,
        charset=settings.mysql.charset,
    )

    await mysql_manager.connect()
    try:
        current_count = await load_target_count(mysql_manager)
        if current_count > 0 and not args.truncate:
            raise RuntimeError(
                "目标表 dwd_aredn_node_connect_status_f 非空。"
                "如需重新初始化，请追加 --truncate。"
            )

        if args.truncate:
            logger.info("开始清空目标表 dwd_aredn_node_connect_status_f")
            await truncate_target(mysql_manager)

        batch_nos = await load_batch_list(mysql_manager, start_batch_no, end_batch_no)
        if not batch_nos:
            logger.warning("未查询到可处理的 ODS 批次数据，初始化结束")
            return

        logger.info(
            "开始初始化 dwd_aredn_node_connect_status_f，批次数=%s，起始批次=%s，结束批次=%s",
            len(batch_nos),
            batch_nos[0],
            batch_nos[-1],
        )
        inserted_count, batch_count = await build_connect_status_facts(mysql_manager, batch_nos)
        logger.info(
            "初始化完成，已处理批次=%s，写入连接事件=%s",
            batch_count,
            inserted_count,
        )
    finally:
        await mysql_manager.close()


if __name__ == "__main__":
    asyncio.run(main())
