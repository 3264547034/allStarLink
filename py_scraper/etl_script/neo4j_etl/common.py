"""Standalone runtime helpers for Neo4j ETL scripts (no link_scraper dependency)."""

from __future__ import annotations

import logging
from neo4j import AsyncGraphDatabase

logger = logging.getLogger(__name__)

# ============================================================
# 写死的连接配置（可根据环境修改）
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
# Neo4j 客户端封装（使用 neo4j）
# ============================================================

from neo4j import AsyncGraphDatabase


class Neo4jClient:
    """Minimal Neo4j driver wrapper for standalone ETL scripts."""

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

    async def close(self) -> None:
        if self._driver:
            await self._driver.close()

    async def read(self, cypher: str, params: dict | None = None) -> list[dict]:
        params = params or {}
        async with self._driver.session() as session:
            result = await session.run(cypher, params)
            records = await result.data()
            return records or []

    async def write(self, cypher: str, params: dict | None = None) -> None:
        params = params or {}
        async with self._driver.session() as session:
            await session.run(cypher, params)


# ============================================================
# MySQL 客户端封装（使用 aiomysql）
# ============================================================

import aiomysql


class MysqlClient:
    """Minimal MySQL client wrapper using aiomysql."""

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


# ============================================================
# ETL 运行时上下文
# ============================================================

class Neo4jEtlRuntime:
    """Standalone ETL runtime with hardcoded connections."""

    def __init__(self) -> None:
        self.neo4j: Neo4jClient | None = None
        self.mysql: MysqlClient | None = None

    async def open(self) -> None:
        """Connect to Neo4j and MySQL."""
        configure_logging()
        self.neo4j = Neo4jClient(NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD)
        await self.neo4j.connect()
        self.mysql = MysqlClient(
            MYSQL_HOST, MYSQL_PORT, MYSQL_USER, MYSQL_PASSWORD, MYSQL_DATABASE, MYSQL_CHARSET
        )
        await self.mysql.connect()

    async def close(self) -> None:
        """Disconnect from Neo4j and MySQL."""
        if self.mysql:
            await self.mysql.close()
        if self.neo4j:
            await self.neo4j.close()

    async def query_success_batches(self, source: str, name: str) -> list[str]:
        """Query successful batches from neo4j_topology_task table."""
        rows = await self.mysql.fetch_all(
            """
            SELECT batch_no
            FROM neo4j_topology_task
            WHERE source = %s
              AND name = %s
              AND status = 'SUCCESS'
            ORDER BY batch_no DESC
            """,
            (source, name),
        )
        return [str(row["batch_no"]) for row in rows]


def configure_logging() -> None:
    """Configure basic logging for standalone scripts."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


def chunked(items: list, batch_size: int):
    """Yield fixed-size chunks for batched writes."""
    for index in range(0, len(items), batch_size):
        yield items[index:index + batch_size]


def to_float(value, default: float | None = None) -> float | None:
    """Convert a value to float with a fallback."""
    if value in (None, ""):
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def to_int(value, default: int | None = None) -> int | None:
    """Convert a value to int with a fallback."""
    if value in (None, ""):
        return default
    try:
        return int(value)
    except (TypeError, ValueError):
        return default