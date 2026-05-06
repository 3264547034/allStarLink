"""Replay AllStarLink ODS topology batches into Neo4j."""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
from datetime import datetime

from common import Neo4jEtlRuntime, chunked, to_float

logger = logging.getLogger(__name__)


class AslNeo4jEtl:
    """Backfill AllStarLink topology edges from ODS batches into Neo4j."""

    NODE_BATCH_SIZE = 500
    RELATION_BATCH_SIZE = 1000

    def __init__(self, runtime: Neo4jEtlRuntime) -> None:
        self.runtime = runtime
        self.mysql = runtime.context.relational_storage_manager
        self.neo4j = runtime.context.graph_storage_manager
        self.task_repository = runtime.task_repository

    async def run(
        self,
        from_batch: str | None = None,
        to_batch: str | None = None,
        limit: int | None = None,
        dry_run: bool = False,
    ) -> None:
        """Execute replay from missing ODS batches to Neo4j."""

        logger.info("asl_neo4j_etl: 任务开始")

        # 1. Resolve the latest successful graph batch.
        # 2. Resolve missing ODS batches in ascending order.
        # 3. Replay each batch independently for clear failure boundaries.
        latest_success = await self.runtime.latest_success_batch("allstarlink", "node_topology")
        pending_batches = await self._load_pending_batches(latest_success, from_batch, to_batch, limit)

        logger.info(
            "asl_neo4j_etl: latest_success_batch=%s pending_batches=%s",
            latest_success,
            pending_batches,
        )
        if dry_run or not pending_batches:
            logger.info("asl_neo4j_etl: 任务结束 dry_run=%s", dry_run)
            return

        for batch_no in pending_batches:
            await self._replay_batch(batch_no)

        logger.info("asl_neo4j_etl: 任务结束")

    async def _load_pending_batches(
        self,
        latest_success: str | None,
        from_batch: str | None,
        to_batch: str | None,
        limit: int | None,
    ) -> list[str]:
        """Load distinct ODS batches that still need Neo4j replay."""

        # 1. Only use ODS rows with connection_info.
        # 2. Allow manual range override.
        # 3. Keep ascending order to preserve temporal consistency.
        conditions = ["connection_info IS NOT NULL"]
        params: dict[str, object] = {}
        if latest_success and not from_batch:
            conditions.append("batch_no > :latest_success")
            params["latest_success"] = int(latest_success)
        if from_batch:
            conditions.append("batch_no >= :from_batch")
            params["from_batch"] = int(from_batch)
        if to_batch:
            conditions.append("batch_no <= :to_batch")
            params["to_batch"] = int(to_batch)
        limit_sql = ""
        if limit:
            limit_sql = " LIMIT :limit"
            params["limit"] = int(limit)
        rows = await self.mysql.execute_query(
            f"""
            SELECT DISTINCT batch_no
            FROM ods_asl_node_detail
            WHERE {' AND '.join(conditions)}
            ORDER BY batch_no ASC
            {limit_sql}
            """,
            params,
        )
        if rows is None:
            raise RuntimeError("load asl pending batches failed")
        return [str(row["batch_no"]) for row in rows]

    async def _replay_batch(self, batch_no: str) -> None:
        """Replay one ASL batch into Neo4j."""

        logger.info("asl_neo4j_etl: 批次开始 batch_no=%s", batch_no)
        try:
            # 1. Load ODS details for this batch.
            # 2. Build graph nodes and deduplicated relations.
            # 3. Write nodes first, then relations.
            details = await self._load_batch_details(batch_no)
            nodes, relations = self._build_graph_payload(details, batch_no)
            await self._upsert_nodes(nodes)
            await self._upsert_relations(relations)
            await self.task_repository.mark_success(batch_no, "allstarlink", "node_topology")
            logger.info(
                "asl_neo4j_etl: 批次完成 batch_no=%s details=%s nodes=%s relations=%s",
                batch_no,
                len(details),
                len(nodes),
                len(relations),
            )
        except Exception as exc:
            await self.task_repository.mark_failed(
                batch_no,
                "allstarlink",
                "node_topology",
                f"{type(exc).__name__}: {exc}",
            )
            logger.exception("asl_neo4j_etl: 批次失败 batch_no=%s", batch_no)

    async def _load_batch_details(self, batch_no: str) -> list[dict]:
        """Load ODS details used to rebuild ASL topology."""

        rows = await self.mysql.execute_query(
            """
            SELECT node_id, node_type, callsign, tone, site_name, is_active, last_seen,
                   latitude, longitude, apprptuptime, total_keyups, total_tx_time,
                   current_link_count, linked_nodes, batch_no, connection_info
            FROM ods_asl_node_detail
            WHERE batch_no = :batch_no
            """,
            {"batch_no": int(batch_no)},
        )
        if rows is None:
            raise RuntimeError(f"load asl ods batch failed, batch_no={batch_no}")
        for row in rows:
            row["linked_nodes"] = self._load_json(row.get("linked_nodes"), [])
            row["connection_info"] = self._load_json(row.get("connection_info"), {})
        return rows

    def _build_graph_payload(self, details: list[dict], batch_no: str) -> tuple[list[dict], list[dict]]:
        """Build ASL graph nodes and edges from ODS details."""

        # 1. Build primary nodes from detail rows.
        # 2. Build linked-node stubs for relation endpoints not present in ODS detail rows.
        # 3. Deduplicate relations by unordered node pair.
        nodes_by_id: dict[str, dict] = {}
        details_by_id = {str(row["node_id"]): row for row in details}
        linked_raw_by_id: dict[str, dict] = {}

        for detail in details:
            node_id = str(detail["node_id"])
            nodes_by_id[node_id] = self._detail_to_node(detail, batch_no)
            for linked in detail.get("linked_nodes") or []:
                target_id = str(linked.get("name") or "")
                if target_id:
                    linked_raw_by_id[target_id] = linked

        for node_id, linked in linked_raw_by_id.items():
            if node_id in nodes_by_id:
                continue
            detail = details_by_id.get(node_id)
            nodes_by_id[node_id] = self._detail_to_node(detail, batch_no) if detail else self._linked_stub_to_node(linked, batch_no)

        relations_by_key: dict[tuple[str, str], dict] = {}
        for detail in details:
            for relation in (detail.get("connection_info") or {}).get("relations", []):
                source_id = str(relation.get("source_id") or "")
                target_id = str(relation.get("target_id") or "")
                if not source_id or not target_id:
                    continue
                key = tuple(sorted((source_id, target_id)))
                relations_by_key[key] = {
                    "src_unique_id": f"{source_id}_{batch_no}",
                    "dst_unique_id": f"{target_id}_{batch_no}",
                    "status": self._relation_status(detail.get("linked_nodes") or [], target_id),
                    "direction": str(relation.get("direction") or ""),
                    "active": True,
                    "batch_no": batch_no,
                    "last_updated": datetime.now().isoformat(),
                }
        return list(nodes_by_id.values()), list(relations_by_key.values())

    @staticmethod
    def _detail_to_node(detail: dict, batch_no: str) -> dict:
        """Convert one ODS detail row to a Neo4j node payload."""

        return {
            "unique_id": f"{detail['node_id']}_{batch_no}",
            "properties": {
                "unique_id": f"{detail['node_id']}_{batch_no}",
                "node_id": str(detail["node_id"]),
                "callsign": str(detail.get("callsign") or ""),
                "node_type": str(detail.get("node_type") or "allstarlink").lower(),
                "lat": to_float(detail.get("latitude"), 0.0),
                "lon": to_float(detail.get("longitude"), 0.0),
                "apprptuptime": detail.get("apprptuptime"),
                "total_keyups": detail.get("total_keyups"),
                "total_tx_time": detail.get("total_tx_time"),
                "last_seen": (
                    detail["last_seen"].isoformat()
                    if hasattr(detail.get("last_seen"), "isoformat")
                    else None
                ),
                "active": True if detail.get("is_active") is None else bool(detail.get("is_active")),
                "updated_at": datetime.now().isoformat(),
                "node_rank": "unknown",
                "features": [],
                "tone": to_float(detail.get("tone")),
                "location_desc": None,
                "hardware_type": "unknown",
                "siteName": detail.get("site_name"),
                "connections": detail.get("current_link_count"),
                "batch_no": batch_no,
            },
        }

    @staticmethod
    def _linked_stub_to_node(linked: dict, batch_no: str) -> dict:
        """Convert one linked-node stub to a Neo4j node payload."""

        server = linked.get("server") if isinstance(linked.get("server"), dict) else {}
        node_id = str(linked.get("name") or "")
        return {
            "unique_id": f"{node_id}_{batch_no}",
            "properties": {
                "unique_id": f"{node_id}_{batch_no}",
                "node_id": node_id,
                "callsign": str(linked.get("callsign") or ""),
                "node_type": "allstarlink" if "Node_ID" in linked else "others",
                "lat": to_float(server.get("Latitude"), 0.0),
                "lon": to_float(server.get("Logitude"), 0.0),
                "apprptuptime": None,
                "total_keyups": None,
                "total_tx_time": None,
                "last_seen": None,
                "active": True,
                "updated_at": datetime.now().isoformat(),
                "node_rank": "unknown",
                "features": [],
                "tone": to_float(linked.get("node_tone")),
                "location_desc": None,
                "hardware_type": "unknown",
                "siteName": server.get("SiteName"),
                "connections": None,
                "batch_no": batch_no,
            },
        }

    async def _upsert_nodes(self, nodes: list[dict]) -> None:
        """Upsert ASL graph nodes into Neo4j."""

        for batch in chunked(nodes, self.NODE_BATCH_SIZE):
            await self.neo4j.execute_write(
                """
                UNWIND $nodes AS node
                MERGE (n:Node {unique_id: node.unique_id})
                ON CREATE SET n = node.properties
                ON MATCH SET n = node.properties
                """,
                nodes=batch,
            )

    async def _upsert_relations(self, relations: list[dict]) -> None:
        """Upsert ASL graph relations into Neo4j."""

        for batch in chunked(relations, self.RELATION_BATCH_SIZE):
            await self.neo4j.execute_write(
                """
                UNWIND $connections AS conn
                MATCH (src:Node {unique_id: conn.src_unique_id})
                MATCH (dst:Node {unique_id: conn.dst_unique_id})
                MERGE (src)-[r:CONNECTED_TO]-(dst)
                SET r.status = conn.status,
                    r.direction = conn.direction,
                    r.last_updated = conn.last_updated,
                    r.active = conn.active,
                    r.batch_no = conn.batch_no
                """,
                connections=batch,
            )

    @staticmethod
    def _relation_status(linked_nodes: list[dict], target_id: str) -> str:
        """Resolve relation status from linked node payload."""

        for linked in linked_nodes:
            if str(linked.get("name") or "") == target_id:
                return str(linked.get("Status") or "Inactive")
        return "Inactive"

    @staticmethod
    def _load_json(value, default):
        """Safely load JSON payloads stored in ODS."""

        if value in (None, ""):
            return default
        if isinstance(value, (dict, list)):
            return value
        try:
            return json.loads(value)
        except (TypeError, ValueError, json.JSONDecodeError):
            return default


async def _async_main(args) -> None:
    runtime = Neo4jEtlRuntime()
    await runtime.open()
    try:
        await AslNeo4jEtl(runtime).run(
            from_batch=args.from_batch,
            to_batch=args.to_batch,
            limit=args.limit,
            dry_run=args.dry_run,
        )
    finally:
        await runtime.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Replay AllStarLink ODS topology batches into Neo4j")
    parser.add_argument("--from-batch", dest="from_batch")
    parser.add_argument("--to-batch", dest="to_batch")
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--dry-run", action="store_true")
    asyncio.run(_async_main(parser.parse_args()))


if __name__ == "__main__":
    main()
