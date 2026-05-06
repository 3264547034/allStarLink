"""DIM 表全量同步：MySQL → ClickHouse。

全量读取 MySQL DIM 表数据，写入 ClickHouse ReplacingMergeTree。
每张表使用 DELETE + INSERT + OPTIMIZE 方案保证数据一致性。

用法:
  python sync_dim_to_ck.py                              # 同步全部 DIM 表
  python sync_dim_to_ck.py --tables dim_asl_node_detail  # 只同步指定表
  python sync_dim_to_ck.py --dry-run                     # 仅打印计划，不执行写入

依赖:
  pip install clickhouse-connect pymysql
"""

from __future__ import annotations

import argparse
import logging
import sys
import time
from pathlib import Path
from typing import Any

import clickhouse_connect

# ── 兼容 py_scraper 路径导入 ──────────────────────────────────────────
CURRENT_FILE = Path(__file__).resolve()
PY_SCRAPER_SRC = CURRENT_FILE.parents[2] / "src"
if str(PY_SCRAPER_SRC) not in sys.path:
    sys.path.insert(0, str(PY_SCRAPER_SRC))

from link_scraper.config.settings import Settings

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
)
logger = logging.getLogger("dim_sync")

# ── DIM 表配置 ────────────────────────────────────────────────────────
# 每张表需定义:
#   mysql_columns - SELECT 的列名（同时也是写入 CK 的列名，extra_ck_columns 除外）
#   extra_ck_columns - CK 有但 MySQL 没有的列（附加在末尾，全填 NULL）
#   ck_order_by - CK ReplacingMergeTree 排序列（仅用于 OPTIMIZE，不影响写入）
#   batch_size - 每批读取/写入行数

DIM_TABLE_CONFIGS: dict[str, dict[str, Any]] = {
    "dim_asl_node_detail": {
        "mysql_columns": [
            "node_id", "node_type", "callsign", "frequency", "tone",
            "owner", "affiliation", "site_name", "features", "affiliation_type",
            "country", "continent", "is_active", "last_seen", "node_rank",
            "mobility_type", "first_seen_at", "create_time", "update_time",
            "latitude", "longitude", "location_desc", "is_mobile", "app_version",
            "is_bridge", "access_webtransceiver", "ip_address", "timezone_offset",
            "is_nnx", "hardware_type", "total_keyups", "history_total_keyups",
            "total_tx_time", "history_tx_time", "avg_talk_length",
            "access_telephoneportal", "access_functionlist", "access_reverseautopatch",
            "seqno", "timeout", "apprptuptime", "totalexecdcommands", "max_uptime",
            "current_link_count", "city",
        ],
        "extra_ck_columns": ["last_info_sync_time"],
        "ck_order_by": "node_id, node_type",
        "batch_size": 5000,
    },
    "dim_aredn_node_detail": {
        "mysql_columns": [
            "id", "name", "callsign", "online", "lat", "lon", "mlat", "mlon",
            "gridsquare", "country", "continent", "city", "lastseen", "firstseen",
            "device_model", "board_id", "hardware", "firmware_mfg", "firmware_version",
            "mesh_gateway", "mesh_supernode", "description",
            "active_tunnel_count", "legacy_tunnel_count", "wireguard_tunnel_count",
            "rf_status", "rf_mode", "uptime", "dtdlink_ip", "freememory",
            "node_details", "tunnels", "meshrf", "sysinfo", "interfaces",
            "batch_no", "create_time", "update_time",
        ],
        "extra_ck_columns": [],
        "ck_order_by": "name",
        "batch_size": 5000,
    },
    "dim_bm_master": {
        "mysql_columns": [
            "id", "batch_no", "master_id", "country", "address",
            "connections", "create_time", "update_time",
        ],
        "extra_ck_columns": [],
        "ck_order_by": "master_id",
        "batch_size": 5000,
    },
    "dim_bm_device": {
        "mysql_columns": [
            "id", "batch_no", "node_id", "callsign", "device_type",
            "hardware", "firmware", "terminal_type", "country", "continent",
            "city", "online", "agent", "tx", "rx", "colorcode",
            "status_code", "status_text", "master_id", "lat", "lon",
            "website", "pep", "agl", "priorityDescription", "description",
            "extra", "create_time", "update_time",
        ],
        "extra_ck_columns": [],
        "ck_order_by": "node_id, device_type",
        "batch_size": 5000,
    },
    "dim_bm_cluster": {
        "mysql_columns": [
            "id", "batch_no", "cluster_id", "name", "master_id",
            "country", "talkgroup", "repeatersOnly", "connections",
            "create_time", "update_time",
        ],
        "extra_ck_columns": [],
        "ck_order_by": "cluster_id",
        "batch_size": 5000,
    },
    "dim_bm_talkgroup": {
        "mysql_columns": [
            "id", "batch_no", "tg_id", "name", "connections",
            "country", "create_time", "update_time", "lat", "lon",
        ],
        "extra_ck_columns": [],
        "ck_order_by": "tg_id",
        "batch_size": 5000,
    },
}


def parse_args() -> argparse.Namespace:
    """解析命令行参数。"""
    parser = argparse.ArgumentParser(
        description="DIM 表全量同步：MySQL → ClickHouse",
    )
    parser.add_argument(
        "--tables",
        nargs="+",
        choices=list(DIM_TABLE_CONFIGS),
        help="指定要同步的表名，不传则同步全部",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="仅打印计划，不实际执行任何写入",
    )
    parser.add_argument(
        "--skip-optimize",
        action="store_true",
        help="跳过 OPTIMIZE TABLE FINAL 步骤",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=5000,
        help="每批读取/写入行数（默认 5000）",
    )
    return parser.parse_args()


def build_select_sql(table_name: str, cfg: dict[str, Any]) -> str:
    """生成 MySQL SELECT 语句。

    对 JSON 类型的列用 CAST(column AS CHAR) 保证 clickhouse_connect 可接收字符串。
    MySQL JSON 列仅 dim_aredn_node_detail 和 dim_bm_device 存在。
    """
    json_columns = {
        "dim_aredn_node_detail": {
            "node_details", "tunnels", "meshrf", "sysinfo", "interfaces",
        },
        "dim_bm_device": {"extra"},
    }
    table_json_cols = json_columns.get(table_name, set())

    col_exprs: list[str] = []
    for col in cfg["mysql_columns"]:
        if col in table_json_cols:
            col_exprs.append(f"CAST({col} AS CHAR) AS {col}")
        else:
            col_exprs.append(col)

    return f"SELECT {', '.join(col_exprs)} FROM {table_name}"


def build_ck_insert_sql(table_name: str, cfg: dict[str, Any]) -> str:
    """生成 ClickHouse INSERT 语句（含 extra_ck_columns NULL 占位）。"""
    all_columns = cfg["mysql_columns"] + cfg["extra_ck_columns"]
    cols_str = ", ".join(all_columns)
    placeholders = ", ".join("?" for _ in all_columns)
    return f"INSERT INTO {table_name} ({cols_str}) VALUES ({placeholders})"


def row_to_ck_tuple(row: tuple, cfg: dict[str, Any]) -> list:
    """将 MySQL 行转为 CK 可接受的数据行。

    处理 JSON 字符串和 None 值，附加 extra_ck_columns（全 NULL）。
    """
    data = list(row)
    # 为 extra_ck_columns 填充 NULL
    data.extend([None] * len(cfg["extra_ck_columns"]))
    return data


def sync_table(
    settings: Settings,
    table_name: str,
    cfg: dict[str, Any],
    dry_run: bool = False,
    skip_optimize: bool = False,
) -> dict[str, Any]:
    """同步单张 DIM 表。

    返回统计信息: {rows_read, rows_written, elapsed_seconds}.
    """
    stats: dict[str, Any] = {
        "rows_read": 0,
        "rows_written": 0,
        "elapsed_seconds": 0.0,
        "status": "pending",
    }
    table_start = time.perf_counter()

    logger.info("─" * 60)
    logger.info("开始同步: %s", table_name)
    logger.info("  MySQL → CK  列数: %d + %d extra",
                len(cfg["mysql_columns"]),
                len(cfg["extra_ck_columns"]))

    mysql_conn = None
    ck_client = None

    try:
        # ── 1. MySQL 连接 ──
        mysql_conn = _mysql_connect(settings)
        ck_client = _ck_connect(settings)

        # ── 2. 全量读取 MySQL ──
        select_sql = build_select_sql(table_name, cfg)
        logger.info("  MySQL 查询: %s", select_sql)

        cursor = mysql_conn.cursor()
        cursor.execute(select_sql)

        if dry_run:
            rows = cursor.fetchall()
            stats["rows_read"] = len(rows)
            stats["status"] = "dry_run"
            logger.info("  [dry-run] 跳过写入，MySQL 共 %s 行", len(rows))
            return stats

        # ── 3. DELETE CK 旧数据 ──
        delete_sql = f"ALTER TABLE {table_name} DELETE WHERE 1=1"
        logger.info("  CK DELETE: %s", delete_sql)
        ck_client.command(delete_sql)
        logger.info("  CK DELETE 完成")

        # ── 4. 分批 INSERT CK ──
        batch_size = cfg["batch_size"]
        insert_sql = build_ck_insert_sql(table_name, cfg)

        total_read = 0
        total_written = 0
        while True:
            rows = cursor.fetchmany(batch_size)
            if not rows:
                break
            total_read += len(rows)

            ck_rows = [row_to_ck_tuple(row, cfg) for row in rows]
            ck_client.insert(
                table_name,
                ck_rows,
                column_names=cfg["mysql_columns"] + cfg["extra_ck_columns"],
            )
            total_written += len(ck_rows)

            if total_read % (batch_size * 10) == 0:
                logger.info("  已读取 %s 行，已写入 %s 行 ...", total_read, total_written)

        stats["rows_read"] = total_read
        stats["rows_written"] = total_written

        logger.info("  CK INSERT 完成: 读取 %s 行, 写入 %s 行", total_read, total_written)

        # ── 5. OPTIMIZE TABLE FINAL ──
        if skip_optimize:
            logger.info("  跳过 OPTIMIZE TABLE FINAL")
        else:
            optimize_sql = f"OPTIMIZE TABLE {table_name} FINAL"
            logger.info("  CK OPTIMIZE: %s", optimize_sql)
            ck_client.command(optimize_sql)
            logger.info("  CK OPTIMIZE 完成")

        stats["status"] = "success"

    except Exception:
        stats["status"] = "failed"
        logger.error("  ❌ 同步失败: %s", table_name, exc_info=True)
        raise

    finally:
        if mysql_conn:
            mysql_conn.close()
        elapsed = time.perf_counter() - table_start
        stats["elapsed_seconds"] = round(elapsed, 2)
        logger.info("  耗时: %.2f 秒", elapsed)
        logger.info("─" * 60)

    return stats


def _mysql_connect(settings: Settings):
    """创建 MySQL 同步连接（非异步，独立于 py_scraper 的事件循环）。"""
    import pymysql
    return pymysql.connect(
        host=settings.mysql.host,
        user=settings.mysql.user,
        password=settings.mysql.password,
        database=settings.mysql.database,
        charset=settings.mysql.charset,
        cursorclass=pymysql.cursors.Cursor,
        # 对大表启用流式读取
        # local_infile=True,
    )


def _ck_connect(settings: Settings):
    """创建 ClickHouse 同步连接。"""
    return clickhouse_connect.get_client(
        host=settings.clickhouse.host,
        port=settings.clickhouse.port,
        username=settings.clickhouse.user,
        password=settings.clickhouse.password,
        database=settings.clickhouse.database,
    )


def main() -> None:
    """主入口。"""
    args = parse_args()

    # 加载配置（优先使用环境变量覆盖）
    settings = Settings.load()
    logger.info("MySQL: %s:%s/%s", settings.mysql.host, 3306, settings.mysql.database)
    logger.info("CK:    %s:%s/%s", settings.clickhouse.host, settings.clickhouse.port, settings.clickhouse.database)

    # 确定要同步的表
    table_names = args.tables or list(DIM_TABLE_CONFIGS)
    logger.info("计划同步 %s 张表: %s", len(table_names), ", ".join(table_names))

    if args.dry_run:
        logger.info("=" * 60)
        logger.info("DRY RUN 模式 - 仅检查不写入")
        logger.info("=" * 60)

    total_start = time.perf_counter()
    results: dict[str, dict[str, Any]] = {}
    has_failure = False

    for table_name in table_names:
        cfg = dict(DIM_TABLE_CONFIGS[table_name])
        cfg["batch_size"] = args.batch_size

        try:
            stats = sync_table(settings, table_name, cfg, dry_run=args.dry_run, skip_optimize=args.skip_optimize)
            results[table_name] = stats
        except Exception:
            results[table_name] = {"status": "failed"}
            has_failure = True

    # ── 汇总 ──
    total_elapsed = time.perf_counter() - total_start
    logger.info("")
    logger.info("=" * 60)
    logger.info("同步汇总")
    logger.info("=" * 60)
    success_count = 0
    for name, stat in results.items():
        s = stat["status"]
        if s == "success":
            success_count += 1
        rows = stat.get("rows_read", 0)
        elapsed = stat.get("elapsed_seconds", 0)
        logger.info("  %-30s %s  (rows=%s, %.2fs)", name, s.upper(), rows, elapsed)
    logger.info("─" * 60)
    logger.info("总计: %s/%s 表成功, 耗时 %.2f 秒", success_count, len(results), total_elapsed)

    sys.exit(1 if has_failure else 0)


if __name__ == "__main__":
    main()
