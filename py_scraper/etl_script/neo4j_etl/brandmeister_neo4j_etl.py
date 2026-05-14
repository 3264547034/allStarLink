"""Replay BrandMeister ODS topology batches into Neo4j."""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
from datetime import datetime, timedelta

from common import Neo4jEtlRuntime, chunked, to_float, to_int

logger = logging.getLogger(__name__)


class BrandMeisterNeo4jEtl:
    """Backfill BrandMeister topology edges from ODS batches into Neo4j."""

    NODE_BATCH_SIZE = 500
    RELATION_BATCH_SIZE = 1000
    SUPPORTED_TASKS = {"device_master", "cluster", "talkgroup"}

    def __init__(self, runtime: Neo4jEtlRuntime) -> None:
        self.runtime = runtime

    async def run(
        self,
        task_name: str,
        from_batch: str | None = None,
        to_batch: str | None = None,
        limit: int | None = None,
        dry_run: bool = False,
    ) -> None:
        """Execute replay for one BrandMeister topology task."""

        if task_name not in self.SUPPORTED_TASKS:
            raise ValueError(f"Unsupported BrandMeister task: {task_name}")

        logger.info("brandmeister_neo4j_etl: 任务开始 task=%s", task_name)
        graph_task_name = f"graph_sync_{task_name}"
        latest_success = await self.runtime.query_success_batches("brandmeister", graph_task_name)
        latest_success = latest_success[0] if latest_success else None
        pending_batches = await self._load_pending_batches(task_name, latest_success, from_batch, to_batch, limit)
        logger.info(
            "brandmeister_neo4j_etl: task=%s latest_success_batch=%s pending_batches=%s",
            task_name,
            latest_success,
            pending_batches,
        )
        if dry_run or not pending_batches:
            logger.info("brandmeister_neo4j_etl: 任务结束 task=%s dry_run=%s", task_name, dry_run)
            return

        for batch_no in pending_batches:
            await self._replay_batch(task_name, batch_no)

        logger.info("brandmeister_neo4j_etl: 任务结束 task=%s", task_name)

    async def _load_pending_batches(
        self,
        task_name: str,
        latest_success: str | None,
        from_batch: str | None,
        to_batch: str | None,
        limit: int | None,
    ) -> list[str]:
        """Load distinct BrandMeister ODS batches pending for one task."""

        table_map = {
            "device_master": "ods_bm_device_all_1h",
            "cluster": "ods_bm_cluster_all_1h",
            "talkgroup": "ods_bm_talkgroup_device_relation_all_1h",
        }
        current_batch_no = datetime.now().strftime("%Y%m%d%H")
        conditions = ["batch_no < %s"]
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
            FROM {table_map[task_name]}
            WHERE {' AND '.join(conditions)}
            ORDER BY batch_no ASC
            {limit_sql}
        """
        rows = await self.runtime.mysql.fetch_all(sql, tuple(params))
        return [str(row["batch_no"]) for row in rows]

    async def _replay_batch(self, task_name: str, batch_no: str) -> None:
        """Replay one BrandMeister batch for the selected task."""

        logger.info("brandmeister_neo4j_etl: 批次开始 task=%s batch_no=%s", task_name, batch_no)
        graph_task_name = f"graph_sync_{task_name}"
        try:
            if task_name == "device_master":
                await self._sync_device_master_batch(batch_no)
            elif task_name == "cluster":
                await self._sync_cluster_batch(batch_no)
            else:
                await self._sync_talkgroup_batch(batch_no)
            await self._mark_success(batch_no, graph_task_name)
            logger.info("brandmeister_neo4j_etl: 批次完成 task=%s batch_no=%s", task_name, batch_no)
        except Exception as exc:
            await self._mark_failed(batch_no, graph_task_name, str(exc))
            logger.exception("brandmeister_neo4j_etl: 批次失败 task=%s batch_no=%s", task_name, batch_no)

    async def _sync_device_master_batch(self, batch_no: str) -> None:
        """Replay one BrandMeister device-master batch."""

        devices = await self._load_device_rows(batch_no)
        masters = await self._load_master_rows(batch_no)
        await self._upsert_device_nodes(devices)
        await self._upsert_master_nodes(masters)
        relations = self._build_device_master_relations(devices)
        await self._sync_device_master_edges(relations)

    async def _sync_cluster_batch(self, batch_no: str) -> None:
        """Replay one BrandMeister cluster batch."""

        clusters = await self._load_cluster_rows(batch_no)
        await self._upsert_cluster_nodes(clusters)
        relations = self._build_cluster_relations(clusters)
        await self._sync_cluster_master_edges(relations)

    async def _sync_talkgroup_batch(self, batch_no: str) -> None:
        """Replay one BrandMeister talkgroup batch."""

        talkgroups = await self._load_talkgroup_rows(batch_no)
        relations = await self._load_talkgroup_relation_rows(batch_no)
        await self._upsert_talkgroup_nodes(talkgroups)
        relations_by_tg: dict[int, list[dict]] = {}
        for relation in relations:
            tg_id = relation.get("tg_id")
            if tg_id is not None:
                relations_by_tg.setdefault(int(tg_id), []).append(relation)
        for talkgroup in talkgroups:
            await self._sync_talkgroup_edges(talkgroup, relations_by_tg.get(int(talkgroup["tg_id"]), []))

    async def _load_device_rows(self, batch_no: str) -> list[dict]:
        """Load BrandMeister device ODS rows."""

        rows = await self.runtime.mysql.fetch_all(
            """
            SELECT batch_no, snapshot_time, node_id, callsign, device_type, hardware, firmware,
                   terminal_type, country, city, agent, tx, rx, colorcode, status_code,
                   status_text, master_id, lat, lon, website, pep, agl,
                   priorityDescription, description, extra
            FROM ods_bm_device_all_1h
            WHERE batch_no = %s
            """,
            (int(batch_no),),
        )
        for row in rows:
            row["extra"] = self._load_json(row.get("extra"), {})
        return rows

    async def _load_master_rows(self, batch_no: str) -> list[dict]:
        """Load BrandMeister master ODS rows."""

        rows = await self.runtime.mysql.fetch_all(
            """
            SELECT batch_no, snapshot_time, master_id, country, address, connections
            FROM ods_bm_master_all_1h
            WHERE batch_no = %s
            """,
            (int(batch_no),),
        )
        return rows

    async def _load_cluster_rows(self, batch_no: str) -> list[dict]:
        """Load BrandMeister cluster ODS rows."""

        rows = await self.runtime.mysql.fetch_all(
            """
            SELECT batch_no, snapshot_time, cluster_id, name, master_id, country,
                   talkgroup, repeatersOnly, connections
            FROM ods_bm_cluster_all_1h
            WHERE batch_no = %s
            """,
            (int(batch_no),),
        )
        return rows

    async def _load_talkgroup_rows(self, batch_no: str) -> list[dict]:
        """Load BrandMeister talkgroup ODS rows."""

        rows = await self.runtime.mysql.fetch_all(
            """
            SELECT batch_no, snapshot_time, tg_id, name, connections, country
            FROM ods_bm_talkgroup_all_1h
            WHERE batch_no = %s
            """,
            (int(batch_no),),
        )
        return rows

    async def _load_talkgroup_relation_rows(self, batch_no: str) -> list[dict]:
        """Load BrandMeister talkgroup-device relation ODS rows."""

        rows = await self.runtime.mysql.fetch_all(
            """
            SELECT batch_no, snapshot_time, tg_id, device_id, slot, relation_type, source
            FROM ods_bm_talkgroup_device_relation_all_1h
            WHERE batch_no = %s
            """,
            (int(batch_no),),
        )
        return rows

    async def _upsert_device_nodes(self, rows: list[dict]) -> None:
        """Upsert BrandMeister device nodes."""

        for batch in chunked(rows, self.NODE_BATCH_SIZE):
            await self.runtime.neo4j.write(
                """
                UNWIND $nodes AS node
                MERGE (d:bm_device {device_type: node.device_type, node_id: node.node_id})
                SET d.callsign = node.callsign,
                    d.hardware = node.hardware,
                    d.firmware = node.firmware,
                    d.terminal_type = node.terminal_type,
                    d.agent = node.agent,
                    d.tx = node.tx,
                    d.rx = node.rx,
                    d.colorcode = node.colorcode,
                    d.status_code = node.status_code,
                    d.status_text = node.status_text,
                    d.master_id = node.master_id,
                    d.country = node.country,
                    d.city = node.city,
                    d.lat = node.lat,
                    d.lon = node.lon,
                    d.website = node.website,
                    d.pep = node.pep,
                    d.agl = node.agl,
                    d.priorityDescription = node.priorityDescription,
                    d.description = node.description,
                    d.extra = node.extra,
                    d.last_batch_no = node.batch_no,
                    d.update_time = node.update_time,
                    d.create_time = coalesce(d.create_time, node.create_time)
                """,
                params={"nodes": [
                    {
                        "device_type": to_int(row.get("device_type"), 0),
                        "node_id": to_int(row.get("node_id"), 0),
                        "callsign": str(row.get("callsign") or ""),
                        "hardware": str(row.get("hardware") or ""),
                        "firmware": str(row.get("firmware") or ""),
                        "terminal_type": str(row.get("terminal_type") or ""),
                        "agent": str(row.get("agent") or ""),
                        "tx": to_float(row.get("tx")),
                        "rx": to_float(row.get("rx")),
                        "colorcode": to_int(row.get("colorcode")),
                        "status_code": to_int(row.get("status_code")),
                        "status_text": str(row.get("status_text") or ""),
                        "master_id": to_int(row.get("master_id")),
                        "country": str(row.get("country") or ""),
                        "city": str(row.get("city") or ""),
                        "lat": to_float(row.get("lat")),
                        "lon": to_float(row.get("lon")),
                        "website": str(row.get("website") or ""),
                        "pep": to_int(row.get("pep")),
                        "agl": to_int(row.get("agl")),
                        "priorityDescription": str(row.get("priorityDescription") or ""),
                        "description": str(row.get("description") or ""),
                        "extra": json.dumps(row.get("extra") or {}, ensure_ascii=True),
                        "batch_no": str(row.get("batch_no") or ""),
                        "create_time": row["snapshot_time"].isoformat() if hasattr(row["snapshot_time"], "isoformat") else str(row["snapshot_time"]),
                        "update_time": row["snapshot_time"].isoformat() if hasattr(row["snapshot_time"], "isoformat") else str(row["snapshot_time"]),
                    }
                    for row in batch
                ]},
            )

    async def _upsert_master_nodes(self, rows: list[dict]) -> None:
        """Upsert BrandMeister master nodes."""

        for batch in chunked(rows, self.NODE_BATCH_SIZE):
            await self.runtime.neo4j.write(
                """
                UNWIND $nodes AS node
                MERGE (m:bm_master {master_id: node.master_id})
                SET m.country = node.country,
                    m.address = node.address,
                    m.connections = node.connections,
                    m.last_batch_no = node.batch_no,
                    m.update_time = node.update_time,
                    m.create_time = coalesce(m.create_time, node.create_time)
                """,
                params={"nodes": [
                    {
                        "master_id": to_int(row.get("master_id"), 0),
                        "country": str(row.get("country") or ""),
                        "address": str(row.get("address") or ""),
                        "connections": to_int(row.get("connections"), 0),
                        "batch_no": str(row.get("batch_no") or ""),
                        "create_time": row["snapshot_time"].isoformat() if hasattr(row["snapshot_time"], "isoformat") else str(row["snapshot_time"]),
                        "update_time": row["snapshot_time"].isoformat() if hasattr(row["snapshot_time"], "isoformat") else str(row["snapshot_time"]),
                    }
                    for row in batch
                ]},
            )

    async def _upsert_cluster_nodes(self, rows: list[dict]) -> None:
        """Upsert BrandMeister cluster nodes."""

        for batch in chunked(rows, self.NODE_BATCH_SIZE):
            await self.runtime.neo4j.write(
                """
                UNWIND $nodes AS node
                MERGE (c:bm_cluster {cluster_id: node.cluster_id})
                SET c.name = node.name,
                    c.master_id = node.master_id,
                    c.country = node.country,
                    c.talkgroup = node.talkgroup,
                    c.repeaters_only = node.repeaters_only,
                    c.connections = node.connections,
                    c.last_batch_no = node.batch_no,
                    c.update_time = node.update_time,
                    c.create_time = coalesce(c.create_time, node.create_time)
                """,
                params={"nodes": [
                    {
                        "cluster_id": to_int(row.get("cluster_id"), 0),
                        "name": str(row.get("name") or ""),
                        "master_id": to_int(row.get("master_id")),
                        "country": str(row.get("country") or ""),
                        "talkgroup": to_int(row.get("talkgroup")),
                        "repeaters_only": to_int(row.get("repeatersOnly"), 0),
                        "connections": to_int(row.get("connections"), 0),
                        "batch_no": str(row.get("batch_no") or ""),
                        "create_time": row["snapshot_time"].isoformat() if hasattr(row["snapshot_time"], "isoformat") else str(row["snapshot_time"]),
                        "update_time": row["snapshot_time"].isoformat() if hasattr(row["snapshot_time"], "isoformat") else str(row["snapshot_time"]),
                    }
                    for row in batch
                ]},
            )

    async def _upsert_talkgroup_nodes(self, rows: list[dict]) -> None:
        """Upsert BrandMeister talkgroup nodes."""

        for batch in chunked(rows, self.NODE_BATCH_SIZE):
            await self.runtime.neo4j.write(
                """
                UNWIND $nodes AS node
                MERGE (tg:bm_talkgroup {tg_id: node.tg_id})
                SET tg.name = node.name,
                    tg.country = node.country,
                    tg.connections = node.connections,
                    tg.last_batch_no = node.batch_no,
                    tg.update_time = node.update_time,
                    tg.create_time = coalesce(tg.create_time, node.create_time)
                """,
                params={"nodes": [
                    {
                        "tg_id": to_int(row.get("tg_id"), 0),
                        "name": str(row.get("name") or ""),
                        "country": str(row.get("country") or ""),
                        "connections": to_int(row.get("connections"), 0),
                        "batch_no": str(row.get("batch_no") or ""),
                        "create_time": row["snapshot_time"].isoformat() if hasattr(row["snapshot_time"], "isoformat") else str(row["snapshot_time"]),
                        "update_time": row["snapshot_time"].isoformat() if hasattr(row["snapshot_time"], "isoformat") else str(row["snapshot_time"]),
                    }
                    for row in batch
                ]},
            )

    @staticmethod
    def _build_device_master_relations(rows: list[dict]) -> list[dict]:
        """Build device-master relations from device ODS rows."""

        relations: dict[str, dict] = {}
        for row in rows:
            device_type = to_int(row.get("device_type"))
            device_id = to_int(row.get("node_id"))
            master_id = to_int(row.get("master_id"))
            if device_type is None or device_id is None or master_id is None:
                continue
            key = f"{device_type}|{device_id}|{master_id}"
            snapshot_time = row["snapshot_time"]
            relations[key] = {
                "device_type": device_type,
                "device_id": device_id,
                "master_id": master_id,
                "batch_no": str(row.get("batch_no") or ""),
                "start_time": snapshot_time.isoformat() if hasattr(snapshot_time, "isoformat") else str(snapshot_time),
                "source": "brandmeister",
            }
        return list(relations.values())

    @staticmethod
    def _build_cluster_relations(rows: list[dict]) -> list[dict]:
        """Build cluster-master relations from cluster ODS rows."""

        relations: dict[str, dict] = {}
        for row in rows:
            cluster_id = to_int(row.get("cluster_id"))
            master_id = to_int(row.get("master_id"))
            if cluster_id is None or master_id is None:
                continue
            key = f"{cluster_id}|{master_id}"
            snapshot_time = row["snapshot_time"]
            relations[key] = {
                "cluster_id": cluster_id,
                "master_id": master_id,
                "batch_no": str(row.get("batch_no") or ""),
                "start_time": snapshot_time.isoformat() if hasattr(snapshot_time, "isoformat") else str(snapshot_time),
                "source": "brandmeister",
            }
        return list(relations.values())

    async def _sync_device_master_edges(self, relations: list[dict]) -> None:
        """Replay temporal `BM_DEVICE_ON_MASTER` edges."""

        if not relations:
            return
        for batch in chunked(relations, self.RELATION_BATCH_SIZE):
            await self.runtime.neo4j.write(
                """
                UNWIND $relations AS rel
                MATCH (d:bm_device {device_type: rel.device_type, node_id: rel.device_id})
                MATCH (m:bm_master {master_id: rel.master_id})
                OPTIONAL MATCH (d)-[existing:BM_DEVICE_ON_MASTER]->(m)
                WHERE existing.end_time IS NULL
                FOREACH (_ IN CASE WHEN existing IS NULL THEN [1] ELSE [] END |
                    CREATE (d)-[:BM_DEVICE_ON_MASTER {
                        start_time: rel.start_time,
                        end_time: null,
                        batch_no: rel.batch_no,
                        source: rel.source,
                        create_time: rel.start_time,
                        update_time: rel.start_time
                    }]->(m)
                )
                FOREACH (_ IN CASE WHEN existing IS NOT NULL THEN [1] ELSE [] END |
                    SET existing.batch_no = rel.batch_no,
                        existing.source = rel.source,
                        existing.update_time = rel.start_time
                )
                """,
                params={"relations": batch},
            )
        device_scope = [{"device_type": item["device_type"], "device_id": item["device_id"]} for item in relations]
        active_keys = [f"{item['device_type']}|{item['device_id']}|{item['master_id']}" for item in relations]
        first = relations[0]
        await self.runtime.neo4j.write(
            """
            UNWIND $device_scope AS scope
            MATCH (d:bm_device {device_type: scope.device_type, node_id: scope.device_id})-[r:BM_DEVICE_ON_MASTER]->(m:bm_master)
            WHERE r.end_time IS NULL
              AND NOT (toString(scope.device_type) + '|' + toString(scope.device_id) + '|' + toString(m.master_id)) IN $active_keys
            SET r.end_time = $end_time,
                r.update_time = $closed_at
            """,
            params={
                "device_scope": device_scope,
                "active_keys": active_keys,
                "end_time": self._previous_hour_iso(first["batch_no"]),
                "closed_at": first["start_time"],
            },
        )

    async def _sync_cluster_master_edges(self, relations: list[dict]) -> None:
        """Replay temporal `BM_CLUSTER_ON_MASTER` edges."""

        if not relations:
            return
        for batch in chunked(relations, self.RELATION_BATCH_SIZE):
            await self.runtime.neo4j.write(
                """
                UNWIND $relations AS rel
                MATCH (c:bm_cluster {cluster_id: rel.cluster_id})
                MATCH (m:bm_master {master_id: rel.master_id})
                OPTIONAL MATCH (c)-[existing:BM_CLUSTER_ON_MASTER]->(m)
                WHERE existing.end_time IS NULL
                FOREACH (_ IN CASE WHEN existing IS NULL THEN [1] ELSE [] END |
                    CREATE (c)-[:BM_CLUSTER_ON_MASTER {
                        start_time: rel.start_time,
                        end_time: null,
                        batch_no: rel.batch_no,
                        source: rel.source,
                        create_time: rel.start_time,
                        update_time: rel.start_time
                    }]->(m)
                )
                FOREACH (_ IN CASE WHEN existing IS NOT NULL THEN [1] ELSE [] END |
                    SET existing.batch_no = rel.batch_no,
                        existing.source = rel.source,
                        existing.update_time = rel.start_time
                )
                """,
                params={"relations": batch},
            )
        cluster_ids = [item["cluster_id"] for item in relations if item.get("cluster_id") is not None]
        active_keys = [f"{item['cluster_id']}|{item['master_id']}" for item in relations]
        first = relations[0]
        await self.runtime.neo4j.write(
            """
            UNWIND $cluster_ids AS cluster_id
            MATCH (c:bm_cluster {cluster_id: cluster_id})-[r:BM_CLUSTER_ON_MASTER]->(m:bm_master)
            WHERE r.end_time IS NULL
              AND NOT (toString(cluster_id) + '|' + toString(m.master_id)) IN $active_keys
            SET r.end_time = $end_time,
                r.update_time = $closed_at
            """,
            params={
                "cluster_ids": cluster_ids,
                "active_keys": active_keys,
                "end_time": self._previous_hour_iso(first["batch_no"]),
                "closed_at": first["start_time"],
            },
        )

    async def _sync_talkgroup_edges(self, talkgroup: dict, relations: list[dict]) -> None:
        """Replay temporal `BM_DEVICE_ACTIVE_ON_TG` edges for one talkgroup."""

        active_device_ids = [to_int(item.get("device_id")) for item in relations if to_int(item.get("device_id")) is not None]
        for batch in chunked(relations, self.RELATION_BATCH_SIZE):
            payload = []
            for item in batch:
                slot_val = item.get("slot")
                payload.append(
                    {
                        "device_id": to_int(item.get("device_id")),
                        "tg_id": to_int(item.get("tg_id")),
                        "slot": None if slot_val in (None, -1, "-1") else to_int(slot_val),
                        "batch_no": str(item.get("batch_no") or ""),
                        "start_time": item["snapshot_time"].isoformat() if hasattr(item["snapshot_time"], "isoformat") else str(item["snapshot_time"]),
                        "source": str(item.get("source") or "brandmeister"),
                    }
                )
            await self.runtime.neo4j.write(
                """
                UNWIND $relations AS rel
                MATCH (d:bm_device {node_id: rel.device_id})
                MATCH (tg:bm_talkgroup {tg_id: rel.tg_id})
                OPTIONAL MATCH (d)-[existing:BM_DEVICE_ACTIVE_ON_TG]->(tg)
                WHERE existing.end_time IS NULL
                FOREACH (_ IN CASE WHEN existing IS NULL THEN [1] ELSE [] END |
                    CREATE (d)-[:BM_DEVICE_ACTIVE_ON_TG {
                        start_time: rel.start_time,
                        end_time: null,
                        batch_no: rel.batch_no,
                        source: rel.source,
                        slot: rel.slot,
                        create_time: rel.start_time,
                        update_time: rel.start_time
                    }]->(tg)
                )
                FOREACH (_ IN CASE WHEN existing IS NOT NULL THEN [1] ELSE [] END |
                    SET existing.batch_no = rel.batch_no,
                        existing.source = rel.source,
                        existing.slot = rel.slot,
                        existing.update_time = rel.start_time
                )
                """,
                params={"relations": payload},
            )
        snapshot_time = talkgroup["snapshot_time"]
        await self.runtime.neo4j.write(
            """
            MATCH (d:bm_device)-[r:BM_DEVICE_ACTIVE_ON_TG]->(tg:bm_talkgroup {tg_id: $tg_id})
            WHERE r.end_time IS NULL
              AND NOT d.node_id IN $active_device_ids
            SET r.end_time = $end_time,
                r.update_time = $closed_at
            """,
            params={
                "tg_id": to_int(talkgroup.get("tg_id"), 0),
                "active_device_ids": active_device_ids,
                "end_time": self._previous_hour_iso(str(talkgroup.get("batch_no") or "")),
                "closed_at": snapshot_time.isoformat() if hasattr(snapshot_time, "isoformat") else str(snapshot_time),
            },
        )

    @staticmethod
    def _previous_hour_iso(batch_no: str) -> str:
        """Convert hour batch number to previous hour ISO timestamp."""
        timestamp = datetime.strptime(batch_no, "%Y%m%d%H")
        return (timestamp - timedelta(hours=1)).isoformat()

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

    async def _mark_success(self, batch_no: str, graph_task_name: str) -> None:
        """Record successful batch in task table."""
        await self.runtime.mysql.execute(
            """
            INSERT INTO neo4j_topology_task (batch_no, source, name, status)
            VALUES (%s, 'brandmeister', %s, 'SUCCESS')
            ON DUPLICATE KEY UPDATE status = 'SUCCESS', error_message = NULL, update_time = NOW()
            """,
            (int(batch_no), graph_task_name),
        )

    async def _mark_failed(self, batch_no: str, graph_task_name: str, error: str) -> None:
        """Record failed batch in task table."""
        await self.runtime.mysql.execute(
            """
            INSERT INTO neo4j_topology_task (batch_no, source, name, status, error_message)
            VALUES (%s, 'brandmeister', %s, 'FAILED', %s)
            ON DUPLICATE KEY UPDATE status = 'FAILED', error_message = %s, update_time = NOW()
            """,
            (int(batch_no), graph_task_name, error[:8000], error[:8000]),
        )


async def _async_main(args) -> None:
    runtime = Neo4jEtlRuntime()
    await runtime.open()
    try:
        await BrandMeisterNeo4jEtl(runtime).run(
            task_name=args.task,
            from_batch=args.from_batch,
            to_batch=args.to_batch,
            limit=args.limit,
            dry_run=args.dry_run,
        )
    finally:
        await runtime.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Replay BrandMeister ODS topology batches into Neo4j")
    parser.add_argument("--task", required=True, choices=["device_master", "cluster", "talkgroup"])
    parser.add_argument("--from-batch", dest="from_batch")
    parser.add_argument("--to-batch", dest="to_batch")
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--dry-run", action="store_true")
    asyncio.run(_async_main(parser.parse_args()))


if __name__ == "__main__":
    main()
