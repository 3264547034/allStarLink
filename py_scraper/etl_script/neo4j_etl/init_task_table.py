"""Initialize neo4j_topology_task table from existing Neo4j data.

This script scans existing nodes in Neo4j to extract all batch_no values
and inserts corresponding SUCCESS records into the MySQL task table.

Usage:
    python init_task_table.py [--source allstarlink|aredn|brandmeister] [--dry-run]

The script requires:
    pip install neo4j aiomysql
"""

from __future__ import annotations

import argparse
import asyncio
import logging
import sys

import aiomysql
import neo4j

logger = logging.getLogger(__name__)

# ============================================================
# 写死的连接配置
# ============================================================

NEO4J_URI = "bolt://8.136.185.180:7687"
NEO4J_USER = "neo4j"
NEO4J_PASSWORD = "0595"

MYSQL_HOST = "120.55.68.52"
MYSQL_PORT = 3306
MYSQL_USER = "root"
MYSQL_PASSWORD = "0595"
MYSQL_DATABASE = "allStarLink"
MYSQL_CHARSET = "utf8mb4"

# ============================================================
# 任务映射配置
# ============================================================

SOURCE_TASK_MAP = {
    "allstarlink": {
        "tasks": ["node_topology"],
        "label": "Node",
    },
    "aredn": {
        "tasks": ["online_snapshot"],
        "label": "Node",
    },
    "brandmeister": {
        "tasks": ["graph_sync_device_master", "graph_sync_cluster", "graph_sync_talkgroup"],
        "labels": ["bm_device", "bm_master", "bm_cluster", "bm_talkgroup"],
    },
}


# ============================================================
# Neo4j 客户端封装
# ============================================================

from neo4j import AsyncGraphDatabase


class Neo4jClient:
    def __init__(self, uri: str, user: str, password: str) -> None:
        self._driver = None
        self._uri = uri
        self._user = user
        self._password = password

    async def connect(self) -> None:
        self._driver = AsyncGraphDatabase.driver(
            self._uri,
            auth=(self._user, self._password),
        )
        await self._driver.verify_connectivity()
        logger.info("Neo4j connected: %s", self._uri)

    async def close(self) -> None:
        if self._driver:
            await self._driver.close()

    async def read(self, cypher: str, params: dict | None = None) -> list[dict]:
        params = params or {}
        async with self._driver.session() as session:
            result = await session.run(cypher, params)
            records = await result.data()
            return records or []


# ============================================================
# MySQL 客户端
# ============================================================

class MysqlClient:
    def __init__(self, host: str, port: int, user: str, password: str, database: str, charset: str) -> None:
        self._host = host
        self._port = port
        self._user = user
        self._password = password
        self._database = database
        self._charset = charset
        self._pool = None

    async def connect(self) -> None:
        self._pool = await aiomysql.create_pool(
            host=self._host,
            port=self._port,
            user=self._user,
            password=self._password,
            db=self._database,
            charset=self._charset,
            autocommit=True,
        )
        logger.info("MySQL connected: %s:%s/%s", self._host, self._port, self._database)

    async def close(self) -> None:
        if self._pool:
            self._pool.close()
            await self._pool.wait_closed()

    async def fetch_all(self, sql: str, params: tuple | None = None) -> list[dict]:
        async with self._pool.acquire() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cur:
                await cur.execute(sql, params)
                rows = await cur.fetchall()
                return list(rows) if rows else []

    async def execute(self, sql: str, params: tuple | None = None) -> None:
        async with self._pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute(sql, params)

    async def executemany(self, sql: str, params_list: list[tuple]) -> None:
        async with self._pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.executemany(sql, params_list)


# ============================================================
# 初始化逻辑
# ============================================================

async def get_existing_task_records(mysql: MysqlClient, source: str) -> set[str]:
    """Get existing (source, name) combinations from task table."""
    rows = await mysql.fetch_all(
        "SELECT DISTINCT source, name FROM neo4j_topology_task WHERE source = %s",
        (source,),
    )
    return {(row["source"], row["name"]) for row in rows}


async def query_batch_nos_from_neo4j(neo4j: Neo4jClient, source: str) -> list[str]:
    """Query all distinct batch_no values from Neo4j nodes."""
    if source == "allstarlink":
        # ASL nodes have batch_no property and node_type = 'allstarlink'
        cypher = """
            MATCH (n:Node)
            WHERE n.batch_no IS NOT NULL
              AND n.node_type IN ['allstarlink', 'others', '']
            RETURN DISTINCT n.batch_no AS batch_no
            ORDER BY n.batch_no
        """
        rows = await neo4j.read(cypher)
        return [str(row["batch_no"]) for row in rows]

    elif source == "aredn":
        # AREDN nodes have batch_no property and node_type = 'Aredn'
        cypher = """
            MATCH (n:Node)
            WHERE n.batch_no IS NOT NULL
              AND n.node_type = 'Aredn'
            RETURN DISTINCT n.batch_no AS batch_no
            ORDER BY n.batch_no
        """
        rows = await neo4j.read(cypher)
        return [str(row["batch_no"]) for row in rows]

    elif source == "brandmeister":
        # BrandMeister: query from multiple label types
        all_batches: dict[str, bool] = {}

        # bm_device nodes
        cypher_device = """
            MATCH (d:bm_device)
            WHERE d.last_batch_no IS NOT NULL
            RETURN DISTINCT d.last_batch_no AS batch_no
        """
        rows = await neo4j.read(cypher_device)
        for row in rows:
            all_batches[str(row["batch_no"])] = True

        # bm_master nodes
        cypher_master = """
            MATCH (m:bm_master)
            WHERE m.last_batch_no IS NOT NULL
            RETURN DISTINCT m.last_batch_no AS batch_no
        """
        rows = await neo4j.read(cypher_master)
        for row in rows:
            all_batches[str(row["batch_no"])] = True

        # bm_cluster nodes
        cypher_cluster = """
            MATCH (c:bm_cluster)
            WHERE c.last_batch_no IS NOT NULL
            RETURN DISTINCT c.last_batch_no AS batch_no
        """
        rows = await neo4j.read(cypher_cluster)
        for row in rows:
            all_batches[str(row["batch_no"])] = True

        # bm_talkgroup nodes
        cypher_talkgroup = """
            MATCH (tg:bm_talkgroup)
            WHERE tg.last_batch_no IS NOT NULL
            RETURN DISTINCT tg.last_batch_no AS batch_no
        """
        rows = await neo4j.read(cypher_talkgroup)
        for row in rows:
            all_batches[str(row["batch_no"])] = True

        return sorted(all_batches.keys())

    return []


async def init_task_table(
    neo4j: Neo4jClient,
    mysql: MysqlClient,
    source: str,
    dry_run: bool = False,
) -> None:
    """Initialize task table for a specific source."""

    config = SOURCE_TASK_MAP.get(source)
    if not config:
        logger.error("Unknown source: %s", source)
        return

    logger.info("=" * 60)
    logger.info("Initializing task table for source: %s", source)
    logger.info("=" * 60)

    # 1. Query existing batches from Neo4j
    logger.info("Querying batch_no from Neo4j...")
    batch_nos = await query_batch_nos_from_neo4j(neo4j, source)
    logger.info("Found %d distinct batches in Neo4j", len(batch_nos))

    if not batch_nos:
        logger.warning("No batches found in Neo4j for source: %s", source)
        return

    # 2. Get existing task records
    existing = await get_existing_task_records(mysql, source)
    logger.info("Found %d existing task combinations in MySQL", len(existing))

    # 3. Generate insert records
    tasks = config["tasks"]
    records_to_insert: list[tuple] = []

    for task_name in tasks:
        if (source, task_name) in existing:
            logger.info("Skipping %s/%s (already exists)", source, task_name)
            continue

        for batch_no in batch_nos:
            records_to_insert.append((int(batch_no), source, task_name, "SUCCESS"))

    logger.info("Will insert %d records (source=%s)", len(records_to_insert), source)

    if dry_run:
        logger.info("[DRY RUN] Sample records:")
        for record in records_to_insert[:10]:
            logger.info("  %s", record)
        if len(records_to_insert) > 10:
            logger.info("  ... and %d more", len(records_to_insert) - 10)
        return

    # 4. Insert records
    if records_to_insert:
        await mysql.executemany(
            """
            INSERT INTO neo4j_topology_task (batch_no, source, name, status)
            VALUES (%s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE status = VALUES(status), update_time = NOW()
            """,
            records_to_insert,
        )
        logger.info("Successfully inserted %d records for %s", len(records_to_insert), source)


async def _async_main(args) -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # Connect to databases
    neo4j = Neo4jClient(NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD)
    mysql = MysqlClient(MYSQL_HOST, MYSQL_PORT, MYSQL_USER, MYSQL_PASSWORD, MYSQL_DATABASE, MYSQL_CHARSET)

    await neo4j.connect()
    await mysql.connect()

    try:
        if args.source:
            # Initialize specific source
            await init_task_table(neo4j, mysql, args.source, args.dry_run)
        else:
            # Initialize all sources
            for source in SOURCE_TASK_MAP.keys():
                await init_task_table(neo4j, mysql, source, args.dry_run)

    finally:
        await mysql.close()
        await neo4j.close()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Initialize neo4j_topology_task table from existing Neo4j data"
    )
    parser.add_argument(
        "--source",
        choices=["allstarlink", "aredn", "brandmeister"],
        help="Specific source to initialize (default: all)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be inserted without actually inserting",
    )
    asyncio.run(_async_main(parser.parse_args()))


if __name__ == "__main__":
    main()
