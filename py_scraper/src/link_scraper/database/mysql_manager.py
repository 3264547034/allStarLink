"""MySQL 基础连接与执行层。"""

import asyncio
import logging
from typing import Any, List, Optional

from sqlalchemy import create_engine, text
from sqlalchemy.pool import QueuePool

from .base import BaseDatabaseManager

logger = logging.getLogger(__name__)


class RelationalStorageManager(BaseDatabaseManager):
    """只负责 MySQL 连接和基础 SQL 执行。"""

    def __init__(self, host: str, user: str, password: str, database: str, charset: str) -> None:
        self.host = host
        self.user = user
        self.password = password
        self.database = database
        self.charset = charset
        self.engine: Optional[create_engine] = None

    async def connect(self) -> None:
        await asyncio.to_thread(self._connect_sync)

    def _connect_sync(self) -> None:
        try:
            db_url = (
                f"mysql+pymysql://{self.user}:{self.password}@"
                f"{self.host}/{self.database}?charset={self.charset}"
            )
            self.engine = create_engine(
                db_url,
                pool_pre_ping=True,
                pool_recycle=3600,
                pool_size=5,
                max_overflow=10,
                poolclass=QueuePool,
            )
            logger.info("已连接到 MySQL: %s/%s", self.host, self.database)
        except Exception as exc:
            logger.error("连接 MySQL 失败: %s", exc)
            raise

    async def close(self) -> None:
        await asyncio.to_thread(self._close_sync)

    def _close_sync(self) -> None:
        if self.engine:
            self.engine.dispose()
            logger.info("MySQL 连接已关闭")

    async def initialize(self) -> None:
        logger.info("MySQL 初始化完成，默认假设表结构已存在")

    async def execute_query(self, query: str, params: Optional[dict[str, Any]] = None) -> Optional[List[dict]]:
        """执行查询语句并返回字典列表。"""

        return await asyncio.to_thread(self._execute_query_sync, query, params)

    def _execute_query_sync(
        self,
        query: str,
        params: Optional[dict[str, Any]] = None,
    ) -> Optional[List[dict]]:
        try:
            with self.engine.connect() as conn:
                result = conn.execute(text(query), params or {})
                if not result.returns_rows:
                    return []

                columns = result.keys()
                rows = result.fetchall()
                return [dict(zip(columns, row)) for row in rows]
        except Exception as exc:
            logger.error("执行查询失败: %s", exc)
            return None

    async def execute_statement(self, query: str, params: Optional[dict[str, Any]] = None) -> None:
        """执行写语句并自动包事务。"""

        await asyncio.to_thread(self._execute_statement_sync, query, params)

    def _execute_statement_sync(
        self,
        query: str,
        params: Optional[dict[str, Any]] = None,
    ) -> None:
        try:
            with self.engine.connect() as conn:
                trans = conn.begin()
                try:
                    conn.execute(text(query), params or {})
                    trans.commit()
                except Exception:
                    trans.rollback()
                    raise
        except Exception as exc:
            logger.error("执行写语句失败: %s", exc)
            raise

    async def execute_transaction(
        self,
        statements: list[tuple[str, Optional[dict[str, Any]] | list[dict[str, Any]]]],
    ) -> None:
        """在单个事务中执行多条写语句，兼容单条参数和 executemany 参数。"""

        await asyncio.to_thread(self._execute_transaction_sync, statements)

    def _execute_transaction_sync(
        self,
        statements: list[tuple[str, Optional[dict[str, Any]] | list[dict[str, Any]]]],
    ) -> None:
        try:
            with self.engine.begin() as conn:
                for query, params in statements:
                    if isinstance(params, list):
                        if not params:
                            continue
                        conn.execute(text(query), params)
                        continue
                    conn.execute(text(query), params or {})
        except Exception as exc:
            logger.error("执行事务失败: %s", exc)
            raise

    async def execute_many(
        self,
        query: str,
        params_list: list[dict[str, Any]],
    ) -> None:
        """在单个事务中批量执行同一条写语句。"""

        if not params_list:
            return

        await asyncio.to_thread(self._execute_many_sync, query, params_list)

    def _execute_many_sync(
        self,
        query: str,
        params_list: list[dict[str, Any]],
    ) -> None:
        try:
            with self.engine.begin() as conn:
                conn.execute(text(query), params_list)
        except Exception as exc:
            logger.error("执行批量写入失败: %s", exc)
            raise

