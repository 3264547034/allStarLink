"""Neo4j topology task logging."""

from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


class Neo4jTopologyTaskRepository:
    """Persist Neo4j topology build task result into MySQL."""

    MAX_ERROR_MESSAGE_LENGTH = 8000

    def __init__(self, mysql_manager) -> None:
        self.mysql_manager = mysql_manager

    async def mark_success(self, batch_no: str, source: str, name: str) -> None:
        await self._upsert(batch_no, source, name, "SUCCESS", None)

    async def mark_failed(self, batch_no: str, source: str, name: str, error_message: str) -> None:
        await self._upsert(
            batch_no,
            source,
            name,
            "FAILED",
            (error_message or "")[: self.MAX_ERROR_MESSAGE_LENGTH],
        )

    async def _upsert(
        self,
        batch_no: str,
        source: str,
        name: str,
        status: str,
        error_message: str | None,
    ) -> None:
        try:
            await self.mysql_manager.execute_statement(
                """
                INSERT INTO neo4j_topology_task
                (batch_no, source, name, status, error_message)
                VALUES
                (:batch_no, :source, :name, :status, :error_message)
                ON DUPLICATE KEY UPDATE
                 status = VALUES(status),
                 error_message = VALUES(error_message),
                 update_time = CURRENT_TIMESTAMP
                """,
                {
                    "batch_no": int(batch_no),
                    "source": source,
                    "name": name,
                    "status": status,
                    "error_message": error_message,
                },
            )
        except Exception as exc:
            logger.error(
                "neo4j_topology_task log write failed, batch_no=%s source=%s name=%s status=%s error=%s",
                batch_no,
                source,
                name,
                status,
                exc,
                exc_info=True,
            )
