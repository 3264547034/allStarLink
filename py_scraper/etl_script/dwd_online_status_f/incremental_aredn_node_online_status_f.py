"""增量补写 AREDN 节点上下线事实表。"""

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
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from link_scraper.config.settings import Settings
from link_scraper.database.mysql_manager import RelationalStorageManager

from init_aredn_node_online_status_f import (
    INSERT_BATCH_SIZE,
    batch_no_to_utc_datetime,
    insert_events,
    load_batch_nodes,
    normalize_batch_no_arg,
)


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="增量补写 dwd_aredn_node_online_status_f")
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
        FROM dwd_aredn_node_online_status_f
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


async def load_latest_node_event_state(
    mysql_manager: RelationalStorageManager,
) -> tuple[dict[str, datetime], dict[str, datetime]]:
    """从事实表恢复每个节点最新在线/离线起点。"""

    rows = await mysql_manager.execute_query(
        """
        SELECT f.name, f.event_type, f.dt
        FROM dwd_aredn_node_online_status_f f
        INNER JOIN (
            SELECT name, MAX(id) AS max_id
            FROM dwd_aredn_node_online_status_f
            GROUP BY name
        ) latest
            ON f.id = latest.max_id
        """
    )

    online_started_at: dict[str, datetime] = {}
    last_offline_at: dict[str, datetime] = {}
    for row in rows or []:
        name = str(row["name"])
        event_type = int(row["event_type"])
        dt = row["dt"]
        if not isinstance(dt, datetime):
            raise ValueError(f"事实表 dt 字段类型异常，节点={name}，dt={dt}")
        if event_type == 1:
            online_started_at[name] = dt
        else:
            last_offline_at[name] = dt
    return online_started_at, last_offline_at


async def build_incremental_facts(
    mysql_manager: RelationalStorageManager,
    latest_fact_batch: int,
    batch_nos: list[int],
) -> tuple[int, int]:
    prev_online_nodes = await load_batch_nodes(mysql_manager, latest_fact_batch)
    prev_batch_dt = batch_no_to_utc_datetime(latest_fact_batch)
    online_started_at, last_offline_at = await load_latest_node_event_state(mysql_manager)

    pending_events: list[dict[str, Any]] = []
    inserted_count = 0

    for index, batch_no in enumerate(batch_nos, start=1):
        current_dt = batch_no_to_utc_datetime(batch_no)
        current_nodes = await load_batch_nodes(mysql_manager, batch_no)
        current_names = set(current_nodes.keys())
        prev_names = set(prev_online_nodes.keys())

        # 1. 当前批次新增出现的节点，记为上线事件。
        for name in sorted(current_names - prev_names):
            offline_duration = 0
            if name in last_offline_at:
                offline_duration = max(0, int((current_dt - last_offline_at[name]).total_seconds()))

            pending_events.append(
                {
                    "name": name,
                    "callsign": current_nodes.get(name),
                    "event_type": 1,
                    "duration": offline_duration,
                    "batch_no": batch_no,
                    "dt": current_dt,
                }
            )
            online_started_at[name] = current_dt
            last_offline_at.pop(name, None)

        # 2. 当前批次消失的节点，记为下线事件。
        for name in sorted(prev_names - current_names):
            online_start = online_started_at.get(name, prev_batch_dt)
            online_duration = max(0, int((current_dt - online_start).total_seconds()))

            pending_events.append(
                {
                    "name": name,
                    "callsign": prev_online_nodes.get(name),
                    "event_type": 0,
                    "duration": online_duration,
                    "batch_no": batch_no,
                    "dt": current_dt,
                }
            )
            last_offline_at[name] = current_dt
            online_started_at.pop(name, None)

        if len(pending_events) >= INSERT_BATCH_SIZE:
            await insert_events(mysql_manager, pending_events)
            inserted_count += len(pending_events)
            logger.info(
                "已写入增量上下线事实 %s 条，当前处理批次 %s/%s",
                inserted_count,
                index,
                len(batch_nos),
            )
            pending_events = []

        prev_online_nodes = current_nodes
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
                "事实表 dwd_aredn_node_online_status_f 为空，请先执行初始化脚本。"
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
            "开始增量补写 dwd_aredn_node_online_status_f，事实表最新批次=%s，待处理批次数=%s，起始批次=%s，结束批次=%s",
            latest_fact_batch,
            len(batch_nos),
            batch_nos[0],
            batch_nos[-1],
        )
        inserted_count, batch_count = await build_incremental_facts(
            mysql_manager,
            latest_fact_batch,
            batch_nos,
        )
        logger.info(
            "增量补写完成，已处理批次=%s，写入上下线事件=%s",
            batch_count,
            inserted_count,
        )
    finally:
        await mysql_manager.close()


if __name__ == "__main__":
    asyncio.run(main())
