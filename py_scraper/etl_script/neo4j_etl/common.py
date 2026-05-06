"""Common runtime helpers for standalone Neo4j ETL scripts."""

from __future__ import annotations

import logging
import sys
from pathlib import Path


# Ensure the standalone ETL scripts can import the production package directly.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
SRC_ROOT = PROJECT_ROOT / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from link_scraper.app.bootstrap import configure_logging
from link_scraper.app.container import AppContainer
from link_scraper.config.settings import Settings
from link_scraper.utils.neo4j_topology_task_repository import Neo4jTopologyTaskRepository

logger = logging.getLogger(__name__)


class Neo4jEtlRuntime:
    """Wrap shared infrastructure lifecycle for standalone ETL scripts."""

    def __init__(self) -> None:
        self.settings: Settings | None = None
        self.container: AppContainer | None = None
        self.context = None
        self.task_repository: Neo4jTopologyTaskRepository | None = None

    async def open(self) -> None:
        """Build the runtime context once before ETL execution."""

        # 1. Configure logging once for consistent script output.
        # 2. Load settings from the same env source as production tasks.
        # 3. Build MySQL / Redis / Neo4j connections through the shared container.
        configure_logging()
        self.settings = Settings.load()
        self.container = AppContainer(self.settings)
        self.context = await self.container.build_context()
        self.task_repository = Neo4jTopologyTaskRepository(self.context.relational_storage_manager)

    async def close(self) -> None:
        """Release infrastructure resources after ETL execution."""

        # 1. Skip quietly if open() never completed.
        # 2. Reuse the shared container close order.
        if self.container and self.context:
            await self.container.close_context(self.context)

    async def latest_success_batch(self, source: str, name: str) -> str | None:
        """Return the latest successful graph batch from `neo4j_topology_task`."""

        # 1. Keep the query local to ETL scripts.
        # 2. Sort by batch_no descending to align with replay use-cases.
        rows = await self.context.relational_storage_manager.execute_query(
            """
            SELECT batch_no
            FROM neo4j_topology_task
            WHERE source = :source
              AND name = :name
              AND status = 'SUCCESS'
            ORDER BY batch_no DESC
            LIMIT 1
            """,
            {"source": source, "name": name},
        ) or []
        if not rows:
            return None
        return str(rows[0]["batch_no"])


def chunked(items: list, batch_size: int):
    """Yield fixed-size chunks for batched MySQL and Neo4j writes."""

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
