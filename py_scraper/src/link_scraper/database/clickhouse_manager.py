"""ClickHouse 基础连接与批量写入层。"""

import logging
from typing import Any, Optional

import clickhouse_connect

from .base import BaseDatabaseManager

logger = logging.getLogger(__name__)


class ClickHouseStorageManager(BaseDatabaseManager):
    """只负责 ClickHouse 连接和基础 SQL 执行。"""

    def __init__(self, host: str, port: int, user: str, password: str, database: str) -> None:
        self.host = host
        self.port = port
        self.user = user
        self.password = password
        self.database = database
        self.client: Optional[clickhouse_connect.driver.Client] = None

    async def connect(self) -> None:
        try:
            self.client = clickhouse_connect.get_client(
                host=self.host,
                port=self.port,
                username=self.user,
                password=self.password,
                database=self.database,
            )
            logger.info("已连接到 ClickHouse: %s:%s/%s", self.host, self.port, self.database)
        except Exception as exc:
            logger.error("连接 ClickHouse 失败: %s", exc)
            raise

    async def close(self) -> None:
        if self.client:
            self.client.close()
            logger.info("ClickHouse 连接已关闭")

    async def initialize(self) -> None:
        logger.info("ClickHouse 初始化完成，默认假设表结构已存在")

    async def insert_rows(self, table: str, rows: list[list], column_names: list[str]) -> None:
        """批量插入数据行。

        Args:
            table: 表名
            rows: 数据行列表，每行为与 column_names 对应的值列表
            column_names: 列名列表
        """
        if not rows:
            return
        self.client.insert(table, rows, column_names=column_names)
        logger.debug("ClickHouse 批量写入完成 table=%s rows=%s", table, len(rows))

    async def execute(self, sql: str, params: Optional[dict[str, Any]] = None) -> None:
        """执行无返回值的 SQL（ALTER、CREATE 等）。"""
        self.client.command(sql, params=params)

    async def query(self, sql: str, params: Optional[dict[str, Any]] = None) -> list[dict[str, Any]]:
        """执行查询并返回字典列表。"""
        result = self.client.query(sql, parameters=params)
        if not result.result_rows:
            return []
        columns = result.column_names
        return [dict(zip(columns, row)) for row in result.result_rows]
