"""增量补写 AREDN 节点连接状态事实表。"""

import argparse
import asyncio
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
from init_aredn_node_connect_status_f import (
    _edge_key,
    insert_events,
    load_batch_edges,
)


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="增量补写 dwd_aredn_node_connect_status_f")
    parser.add_argument(
        "--end-batch-no",
        type=str,
        default=None,
        help="仅处理小于等于该批次号的增量数据",
    )
    return parser.parse_args()


async def load_latest_fact_batch(mysql_manager: RelationalStorageManager) -> int | None:
    rows = await mysql_manager.execute_query(
        """
        SELECT MAX(batch_no) AS latest_batch_no
        FROM dwd_aredn_node_connect_status_f
        """
    )
    if not rows or rows[0].get("latest_batch_no") is None:
        return None
    return int(rows[0]["latest_batch_no"])


async def load_latest_ods_batch(mysql_manager: RelationalStorageManager) -> int | None:
    rows = await mysql_manager.execute_query(
        """
        SELECT MAX(batch_no) AS latest_batch_no
        FROM ods_aredn_node_online_details
        """
    )
    if not rows or rows[0].get("latest_batch_no") is None:
        return None
    return int(rows[0]["latest_batch_no"])


async def load_incremental_batch_list(
    mysql_manager: RelationalStorageManager,
    latest_fact_batch: int,
    end_batch_no: str | None,
) -> list[int]:
    rows = await mysql_manager.execute_query(
        """
        SELECT DISTINCT batch_no
        FROM ods_aredn_node_online_details
        WHERE batch_no IS NOT NULL
          AND batch_no > :latest_fact_batch
          AND (:end_batch_no IS NULL OR CAST(batch_no AS CHAR) <= :end_batch_no)
        ORDER BY batch_no
        """,
        {
            "latest_fact_batch": latest_fact_batch,
            "end_batch_no": end_batch_no,
        },
    )
    return [int(row["batch_no"]) for row in (rows or []) if row.get("batch_no") is not None]


async def load_latest_edge_event_state(
    mysql_manager: RelationalStorageManager,
) -> tuple[dict[tuple[str, str, str], datetime], dict[tuple[str, str, str], datetime]]:
    """从事实表恢复每条有向边最新的连接/断开起点。"""

    rows = await mysql_manager.execute_query(
        """
        SELECT f.src, f.dst, f.link_type, f.event_type, f.dt
        FROM dwd_aredn_node_connect_status_f f
        INNER JOIN (
            SELECT src, dst, COALESCE(link_type, '') AS normalized_link_type, MAX(id) AS max_id
            FROM dwd_aredn_node_connect_status_f
            GROUP BY src, dst, COALESCE(link_type, '')
        ) latest
            ON f.id = latest.max_id
        """
    )

    connected_started_at: dict[tuple[str, str, str], datetime] = {}
    last_disconnected_at: dict[tuple[str, str, str], datetime] = {}
    for row in rows or []:
        key = _edge_key(
            str(row["src"]),
            str(row["dst"]),
            str(row.get("link_type") or ""),
        )
        dt = row["dt"]
        if not isinstance(dt, datetime):
            raise ValueError(f"事实表 dt 字段类型异常，edge={key}，dt={dt}")
        if int(row["event_type"]) == 1:
            connected_started_at[key] = dt
        else:
            last_disconnected_at[key] = dt
    return connected_started_at, last_disconnected_at


async def build_incremental_connect_facts(
    mysql_manager: RelationalStorageManager,
    latest_fact_batch: int,
    batch_nos: list[int],
) -> tuple[int, int]:
    prev_edges = await load_batch_edges(mysql_manager, latest_fact_batch)
    prev_batch_dt = batch_no_to_utc_datetime(latest_fact_batch)
    connected_started_at, last_disconnected_at = await load_latest_edge_event_state(mysql_manager)

    pending_events: list[dict[str, Any]] = []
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
            connected_at = connected_started_at.get(edge_key, prev_batch_dt)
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
                "已写入增量连接状态事实 %s 条，当前处理批次 %s/%s",
                inserted_count,
                index,
                len(batch_nos),
            )
            pending_events = []

        prev_edges = current_edges
        prev_batch_dt = current_dt

    if pending_events:
        await insert_events(mysql_manager, pending_events)
        inserted_count += len(pending_events)

    return inserted_count, len(batch_nos)


async def main() -> None:
    args = parse_args()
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
        latest_fact_batch = await load_latest_fact_batch(mysql_manager)
        if latest_fact_batch is None:
            raise RuntimeError(
                "事实表 dwd_aredn_node_connect_status_f 为空，请先执行初始化脚本。"
            )

        latest_ods_batch = await load_latest_ods_batch(mysql_manager)
        if latest_ods_batch is None:
            logger.warning("ODS 表 ods_aredn_node_online_details 为空，无增量可处理")
            return

        if latest_ods_batch <= latest_fact_batch:
            logger.info(
                "无需增量处理，事实表最新批次=%s，ODS最新批次=%s",
                latest_fact_batch,
                latest_ods_batch,
            )
            return

        batch_nos = await load_incremental_batch_list(
            mysql_manager,
            latest_fact_batch,
            end_batch_no,
        )
        if not batch_nos:
            logger.info(
                "未找到需要补写的增量批次，事实表最新批次=%s，ODS最新批次=%s",
                latest_fact_batch,
                latest_ods_batch,
            )
            return

        logger.info(
            "开始增量补写 dwd_aredn_node_connect_status_f，事实表最新批次=%s，待处理批次数=%s，起始批次=%s，结束批次=%s",
            latest_fact_batch,
            len(batch_nos),
            batch_nos[0],
            batch_nos[-1],
        )
        inserted_count, batch_count = await build_incremental_connect_facts(
            mysql_manager,
            latest_fact_batch,
            batch_nos,
        )
        logger.info(
            "增量补写完成，已处理批次=%s，写入连接事件=%s",
            batch_count,
            inserted_count,
        )
    finally:
        await mysql_manager.close()


if __name__ == "__main__":
    asyncio.run(main())
