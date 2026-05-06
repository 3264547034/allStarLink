"""初始化 AREDN 节点上下线事实表。"""

import argparse
import asyncio
import logging
import sys
from datetime import datetime, timedelta, timezone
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


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

CN_TZ = timezone(timedelta(hours=8))
UTC_TZ = timezone.utc
INSERT_BATCH_SIZE = 2000


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="从 ODS 初始化 dwd_aredn_node_online_status_f")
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


def normalize_batch_no_arg(batch_no: str | None) -> str | None:
    """校验命令行传入的批次号参数必须为 10 位小时批次。"""

    if batch_no is None:
        return None

    digits = "".join(ch for ch in batch_no.strip() if ch.isdigit())
    if len(digits) != 10:
        raise ValueError(f"批次号参数必须为 10 位 YYYYMMDDHH，实际值: {batch_no}")
    return digits


def batch_no_to_utc_datetime(batch_no: str | int) -> datetime:
    """将东八区 10 位小时批次号转换为 UTC 时间。"""

    digits = "".join(ch for ch in str(batch_no).strip() if ch.isdigit())
    if len(digits) != 10:
        raise ValueError(f"AREDN 批次号必须为 10 位 YYYYMMDDHH，实际值: {batch_no}")

    local_dt = datetime.strptime(digits, "%Y%m%d%H")

    return local_dt.replace(tzinfo=CN_TZ).astimezone(UTC_TZ).replace(tzinfo=None)


async def load_target_count(mysql_manager: RelationalStorageManager) -> int:
    rows = await mysql_manager.execute_query(
        "SELECT COUNT(1) AS cnt FROM dwd_aredn_node_online_status_f"
    )
    return int((rows or [{"cnt": 0}])[0]["cnt"] or 0)


async def truncate_target(mysql_manager: RelationalStorageManager) -> None:
    await mysql_manager.execute_statement("TRUNCATE TABLE dwd_aredn_node_online_status_f")


async def load_batch_list(
    mysql_manager: RelationalStorageManager,
    start_batch_no: str | None,
    end_batch_no: str | None,
) -> list[int]:
    query = """
    SELECT DISTINCT batch_no
    FROM ods_aredn_node_online_details
    WHERE batch_no IS NOT NULL
      AND (:start_batch_no IS NULL OR CAST(batch_no AS CHAR) >= :start_batch_no)
      AND (:end_batch_no IS NULL OR CAST(batch_no AS CHAR) <= :end_batch_no)
    ORDER BY batch_no
    """
    rows = await mysql_manager.execute_query(
        query,
        {
            "start_batch_no": start_batch_no,
            "end_batch_no": end_batch_no,
        },
    )
    return [int(row["batch_no"]) for row in (rows or []) if row.get("batch_no") is not None]


async def load_batch_nodes(
    mysql_manager: RelationalStorageManager,
    batch_no: int,
) -> dict[str, str | None]:
    rows = await mysql_manager.execute_query(
        """
        SELECT name, MAX(callsign) AS callsign
        FROM ods_aredn_node_online_details
        WHERE batch_no = :batch_no
          AND name IS NOT NULL
          AND name <> ''
        GROUP BY name
        """,
        {"batch_no": batch_no},
    )
    return {
        str(row["name"]): (str(row["callsign"]) if row.get("callsign") not in (None, "") else None)
        for row in (rows or [])
    }


async def insert_events(
    mysql_manager: RelationalStorageManager,
    events: list[dict[str, Any]],
) -> None:
    if not events:
        return

    await mysql_manager.execute_many(
        """
        INSERT INTO dwd_aredn_node_online_status_f
        (`name`, `callsign`, `event_type`, `duration`, `batch_no`, `dt`)
        VALUES
        (:name, :callsign, :event_type, :duration, :batch_no, :dt)
        """,
        events,
    )


async def build_online_status_facts(
    mysql_manager: RelationalStorageManager,
    batch_nos: list[int],
) -> tuple[int, int]:
    pending_events: list[dict[str, Any]] = []
    prev_online_nodes: dict[str, str | None] = {}
    online_started_at: dict[str, datetime] = {}
    last_offline_at: dict[str, datetime] = {}
    inserted_count = 0

    for index, batch_no in enumerate(batch_nos, start=1):
        current_dt = batch_no_to_utc_datetime(batch_no)
        current_nodes = await load_batch_nodes(mysql_manager, batch_no)
        current_names = set(current_nodes.keys())
        prev_names = set(prev_online_nodes.keys())

        # 1. 新上线节点：当前批次出现，但上一个全局批次未出现。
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

        # 2. 新下线节点：上一个全局批次出现，但当前批次未出现。
        for name in sorted(prev_names - current_names):
            online_start = online_started_at.get(name)
            online_duration = 0
            if online_start is not None:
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
            logger.info("已写入上下线事实 %s 条，当前处理批次 %s/%s", inserted_count, index, len(batch_nos))
            pending_events = []

        prev_online_nodes = current_nodes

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
                "目标表 dwd_aredn_node_online_status_f 非空。"
                "如需重新初始化，请追加 --truncate。"
            )

        if args.truncate:
            logger.info("开始清空目标表 dwd_aredn_node_online_status_f")
            await truncate_target(mysql_manager)

        batch_nos = await load_batch_list(
            mysql_manager,
            start_batch_no,
            end_batch_no,
        )
        if not batch_nos:
            logger.warning("未查询到可处理的 ODS 批次数据，初始化结束")
            return

        logger.info(
            "开始初始化 dwd_aredn_node_online_status_f，批次数=%s，起始批次=%s，结束批次=%s",
            len(batch_nos),
            batch_nos[0],
            batch_nos[-1],
        )
        inserted_count, batch_count = await build_online_status_facts(mysql_manager, batch_nos)
        logger.info(
            "初始化完成，已处理批次=%s，写入上下线事件=%s",
            batch_count,
            inserted_count,
        )
    finally:
        await mysql_manager.close()


if __name__ == "__main__":
    asyncio.run(main())
