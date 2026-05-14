"""Replay AREDN ODS topology batches into Neo4j."""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
from datetime import datetime

from common import Neo4jEtlRuntime, chunked, to_float

logger = logging.getLogger(__name__)


class ArednNeo4jEtl:
    """Backfill AREDN topology edges from ODS batches into Neo4j."""

    NODE_BATCH_SIZE = 500
    RELATION_BATCH_SIZE = 1000

    def __init__(self, runtime: Neo4jEtlRuntime) -> None:
        self.runtime = runtime

    async def run(
        self,
        from_batch: str | None = None,
        to_batch: str | None = None,
        limit: int | None = None,
        dry_run: bool = False,
    ) -> None:
        """Execute replay from missing AREDN ODS batches to Neo4j."""

        logger.info("aredn_neo4j_etl: 任务开始")
        latest_success = await self.runtime.query_success_batches("aredn", "online_snapshot")
        latest_success = latest_success[0] if latest_success else None
        pending_batches = await self._load_pending_batches(latest_success, from_batch, to_batch, limit)
        logger.info(
            "aredn_neo4j_etl: latest_success_batch=%s pending_batches=%s",
            latest_success,
            pending_batches,
        )
        if dry_run or not pending_batches:
            logger.info("aredn_neo4j_etl: 任务结束 dry_run=%s", dry_run)
            return

        for batch_no in pending_batches:
            await self._replay_batch(batch_no)

        logger.info("aredn_neo4j_etl: 任务结束")

    async def _load_pending_batches(
        self,
        latest_success: str | None,
        from_batch: str | None,
        to_batch: str | None,
        limit: int | None,
    ) -> list[str]:
        """Load distinct AREDN ODS batches pending for graph replay."""

        current_batch_no = datetime.now().strftime("%Y%m%d%H")
        conditions = ["connection_info IS NOT NULL", "batch_no < %s"]
        params = [int(current_batch_no)]
        if latest_success and not from_batch:
            conditions.append("batch_no > %s")
            params.append(int(latest_success))
        if from_batch:
            conditions.append("batch_no >= %s")
            params.append(int(from_batch))
        if to_batch:
            conditions.append("batch_no <= %s")
            params.append(int(to_batch))
        limit_sql = ""
        if limit:
            limit_sql = " LIMIT %s"
            params.append(int(limit))
        sql = f"""
            SELECT DISTINCT batch_no
            FROM ods_aredn_node_online_details
            WHERE {' AND '.join(conditions)}
            ORDER BY batch_no ASC
            {limit_sql}
        """
        rows = await self.runtime.mysql.fetch_all(sql, tuple(params))
        return [str(row["batch_no"]) for row in rows]

    async def _replay_batch(self, batch_no: str) -> None:
        """Replay one AREDN batch into Neo4j."""

        logger.info("aredn_neo4j_etl: 批次开始 batch_no=%s", batch_no)
        try:
            rows = await self._load_batch_rows(batch_no)
            nodes, links = self._build_graph_payload(rows, batch_no)
            await self._upsert_nodes(nodes)
            await self._upsert_relations(links)
            await self._mark_success(batch_no)
            logger.info(
                "aredn_neo4j_etl: 批次完成 batch_no=%s nodes=%s links=%s",
                batch_no,
                len(nodes),
                len(links),
            )
        except Exception as exc:
            await self._mark_failed(batch_no, str(exc))
            logger.exception("aredn_neo4j_etl: 批次失败 batch_no=%s", batch_no)

    async def _load_batch_rows(self, batch_no: str) -> list[dict]:
        """Load ODS rows used to rebuild AREDN graph topology."""

        rows = await self.runtime.mysql.fetch_all(
            """
            SELECT name, callsign, lat, lon, mlat, mlon, interfaces, connection_info, batch_no
            FROM ods_aredn_node_online_details
            WHERE batch_no = %s
            """,
            (int(batch_no),),
        )
        for row in rows:
            row["interfaces"] = self._load_json(row.get("interfaces"), [])
            row["connection_info"] = self._load_json(row.get("connection_info"), {})
        return rows

    def _build_graph_payload(self, rows: list[dict], batch_no: str) -> tuple[list[dict], list[dict]]:
        """Build AREDN graph nodes and deduplicated links from ODS rows."""

        name_lookup: dict[str, str] = {}
        for row in rows:
            normalized = self._normalize_name(row.get("name"))
            if normalized and normalized not in name_lookup:
                name_lookup[normalized] = str(row.get("name") or "")

        nodes = [self._row_to_node(row, batch_no) for row in rows]
        relations_by_key: dict[tuple[str, str], dict] = {}
        now = datetime.now().isoformat()
        for row in rows:
            source_name = str(row.get("name") or "")
            source_normalized = self._normalize_name(source_name)
            for relation in (row.get("connection_info") or {}).get("relations", []):
                target_name = name_lookup.get(self._normalize_name(relation.get("target_id")))
                if not source_normalized or not target_name or target_name == source_name:
                    continue
                pair_key = tuple(sorted((source_normalized, self._normalize_name(target_name))))
                relations_by_key[pair_key] = {
                    "src_unique_id": f"{source_name}_{batch_no}",
                    "dst_unique_id": f"{target_name}_{batch_no}",
                    "batch_no": batch_no,
                    "link_type": str(relation.get("link_type") or ""),
                    "create_time": now,
                    "update_time": now,
                }
        return nodes, list(relations_by_key.values())

    @staticmethod
    def _row_to_node(row: dict, batch_no: str) -> dict:
        """Convert one AREDN ODS row to a Neo4j node payload."""

        lat = to_float(row.get("mlat"), None)
        lon = to_float(row.get("mlon"), None)
        if lat is None:
            lat = to_float(row.get("lat"), 0.0)
        if lon is None:
            lon = to_float(row.get("lon"), 0.0)
        now = datetime.now().isoformat()
        return {
            "unique_id": f"{row['name']}_{batch_no}",
            "active": True,
            "batch_no": batch_no,
            "callsign": str(row.get("callsign") or ""),
            "name": str(row.get("name") or ""),
            "connections": len((row.get("connection_info") or {}).get("relations", [])),
            "continent": "",
            "country": "",
            "city": "",
            "lat": lat,
            "lon": lon,
            "node_type": "Aredn",
            "interfaces": json.dumps(row.get("interfaces") or [], ensure_ascii=True),
            "create_time": now,
            "update_time": now,
        }

    async def _upsert_nodes(self, nodes: list[dict]) -> None:
        """Upsert AREDN graph nodes into Neo4j."""

        for batch in chunked(nodes, self.NODE_BATCH_SIZE):
            await self.runtime.neo4j.write(
                """
                UNWIND $nodes AS node
                MERGE (n:Node {unique_id: node.unique_id})
                SET n.active = node.active,
                    n.batch_no = node.batch_no,
                    n.callsign = node.callsign,
                    n.name = node.name,
                    n.connections = node.connections,
                    n.continent = node.continent,
                    n.country = node.country,
                    n.city = node.city,
                    n.lat = node.lat,
                    n.lon = node.lon,
                    n.node_type = node.node_type,
                    n.interfaces = node.interfaces,
                    n.create_time = node.create_time,
                    n.update_time = node.update_time
                """,
                params={"nodes": batch},
            )

    async def _upsert_relations(self, links: list[dict]) -> None:
        """Upsert AREDN graph relations into Neo4j."""

        if not links:
            return

        unique_ids = sorted(
            {item["src_unique_id"] for item in links} | {item["dst_unique_id"] for item in links}
        )
        existing_ids: set[str] = set()
        for batch in chunked(unique_ids, self.NODE_BATCH_SIZE):
            rows = await self.runtime.neo4j.read(
                """
                UNWIND $unique_ids AS unique_id
                MATCH (n:Node {unique_id: unique_id})
                RETURN unique_id
                """,
                params={"unique_ids": batch},
            )
            existing_ids.update(row["unique_id"] for row in rows)
        valid_links = [
            link
            for link in links
            if link["src_unique_id"] in existing_ids and link["dst_unique_id"] in existing_ids
        ]
        for batch in chunked(valid_links, self.RELATION_BATCH_SIZE):
            await self.runtime.neo4j.write(
                """
                UNWIND $links AS link
                MATCH (src:Node {unique_id: link.src_unique_id})
                MATCH (dst:Node {unique_id: link.dst_unique_id})
                MERGE (src)-[r:CONNECTED_TO]->(dst)
                SET r.batch_no = link.batch_no,
                    r.linkType = link.link_type,
                    r.create_time = link.create_time,
                    r.update_time = link.update_time
                """,
                params={"links": batch},
            )

    @staticmethod
    def _normalize_name(value) -> str:
        """Normalize AREDN node names for stable link matching."""

        normalized = str(value or "").strip().lower()
        if normalized.endswith(".local.mesh"):
            normalized = normalized[: -len(".local.mesh")]
        return normalized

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

    async def _mark_success(self, batch_no: str) -> None:
        """Record successful batch in task table."""
        await self.runtime.mysql.execute(
            """
            INSERT INTO neo4j_topology_task (batch_no, source, name, status)
            VALUES (%s, 'aredn', 'online_snapshot', 'SUCCESS')
            ON DUPLICATE KEY UPDATE status = 'SUCCESS', error_message = NULL, update_time = NOW()
            """,
            (int(batch_no),),
        )

    async def _mark_failed(self, batch_no: str, error: str) -> None:
        """Record failed batch in task table."""
        await self.runtime.mysql.execute(
            """
            INSERT INTO neo4j_topology_task (batch_no, source, name, status, error_message)
            VALUES (%s, 'aredn', 'online_snapshot', 'FAILED', %s)
            ON DUPLICATE KEY UPDATE status = 'FAILED', error_message = %s, update_time = NOW()
            """,
            (int(batch_no), error[:8000], error[:8000]),
        )


async def _async_main(args) -> None:
    runtime = Neo4jEtlRuntime()
    await runtime.open()
    try:
        await ArednNeo4jEtl(runtime).run(
            from_batch=args.from_batch,
            to_batch=args.to_batch,
            limit=args.limit,
            dry_run=args.dry_run,
        )
    finally:
        await runtime.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Replay AREDN ODS topology batches into Neo4j")
    parser.add_argument("--from-batch", dest="from_batch")
    parser.add_argument("--to-batch", dest="to_batch")
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--dry-run", action="store_true")
    asyncio.run(_async_main(parser.parse_args()))


if __name__ == "__main__":
    main()