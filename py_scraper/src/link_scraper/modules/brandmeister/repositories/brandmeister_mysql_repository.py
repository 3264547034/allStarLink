"""BrandMeister repository — ODS → MySQL, DIM → MySQL. """

from __future__ import annotations

import json
from decimal import Decimal
from datetime import datetime
from typing import TYPE_CHECKING

from ..models.domain import (
    BrandMeisterClusterSnapshot,
    BrandMeisterDeviceSnapshot,
    BrandMeisterMasterSnapshot,
    BrandMeisterRelationSnapshot,
    BrandMeisterTalkgroupSnapshot,
)

if TYPE_CHECKING:
    from ....database.mysql_manager import RelationalStorageManager


class BrandMeisterMySQLRepository:
    """负责 BrandMeister 持久化：ODS → MySQL，DIM → MySQL。"""

    BATCH_SIZE = 500

    # ── MySQL ODS 表列定义 ─────────────────────────────────────────────
    ODS_COL_COUNT = ["batch_no", "snapshot_time", "device_type", "count"]
    ODS_COL_MASTER = [
        "batch_no", "snapshot_time", "master_id", "country", "address",
        "connections",
    ]
    ODS_COL_DEVICE = [
        "batch_no", "snapshot_time", "node_id", "callsign", "device_type",
        "hardware", "firmware", "terminal_type", "agent", "tx", "rx", "colorcode",
        "status_code", "status_text", "master_id", "country", "lat", "lon", "city",
        "website", "pep", "agl", "priorityDescription", "description", "extra",
        "connection_info",
    ]
    ODS_COL_CLUSTER = [
        "batch_no", "snapshot_time", "cluster_id", "name", "master_id",
        "country", "talkgroup", "repeatersOnly", "connections",
    ]
    ODS_COL_TALKGROUP = [
        "batch_no", "snapshot_time", "tg_id", "name", "connections",
        "country", "connection_info",
    ]
    ODS_COL_RELATION = [
        "batch_no", "snapshot_time", "tg_id", "device_id", "slot",
        "relation_type", "source",
    ]

    # ── MySQL ODS 表 INSERT SQL ────────────────────────────────────
    ODS_COUNT_INSERT_SQL = """
        INSERT INTO ods_bm_device_online_count_all_1h
        (batch_no, snapshot_time, device_type, count)
        VALUES (:batch_no, :snapshot_time, :device_type, :count)
        ON DUPLICATE KEY UPDATE
            snapshot_time = VALUES(snapshot_time),
            count = VALUES(count)
    """
    ODS_MASTER_INSERT_SQL = """
        INSERT INTO ods_bm_master_all_1h
        (batch_no, snapshot_time, master_id, country, address, connections)
        VALUES (:batch_no, :snapshot_time, :master_id, :country, :address, :connections)
        ON DUPLICATE KEY UPDATE
            snapshot_time = VALUES(snapshot_time),
            country = VALUES(country),
            address = VALUES(address),
            connections = VALUES(connections)
    """
    ODS_DEVICE_INSERT_SQL = """
        INSERT INTO ods_bm_device_all_1h
        (batch_no, snapshot_time, node_id, callsign, device_type, hardware, firmware,
         terminal_type, agent, tx, rx, colorcode, status_code, status_text, master_id,
         country, lat, lon, city, website, pep, agl, priorityDescription, description,
         extra, connection_info)
        VALUES (:batch_no, :snapshot_time, :node_id, :callsign, :device_type, :hardware,
                :firmware, :terminal_type, :agent, :tx, :rx, :colorcode, :status_code,
                :status_text, :master_id, :country, :lat, :lon, :city, :website, :pep,
                :agl, :priorityDescription, :description, :extra, :connection_info)
        ON DUPLICATE KEY UPDATE
            snapshot_time = VALUES(snapshot_time),
            callsign = VALUES(callsign),
            hardware = VALUES(hardware),
            firmware = VALUES(firmware),
            terminal_type = VALUES(terminal_type),
            agent = VALUES(agent),
            tx = VALUES(tx),
            rx = VALUES(rx),
            colorcode = VALUES(colorcode),
            status_code = VALUES(status_code),
            status_text = VALUES(status_text),
            master_id = VALUES(master_id),
            country = VALUES(country),
            lat = VALUES(lat),
            lon = VALUES(lon),
            city = VALUES(city),
            website = VALUES(website),
            pep = VALUES(pep),
            agl = VALUES(agl),
            priorityDescription = VALUES(priorityDescription),
            description = VALUES(description),
            extra = VALUES(extra),
            connection_info = VALUES(connection_info)
    """
    ODS_CLUSTER_INSERT_SQL = """
        INSERT INTO ods_bm_cluster_all_1h
        (batch_no, snapshot_time, cluster_id, name, master_id, country, talkgroup,
         repeatersOnly, connections)
        VALUES (:batch_no, :snapshot_time, :cluster_id, :name, :master_id, :country,
                :talkgroup, :repeatersOnly, :connections)
        ON DUPLICATE KEY UPDATE
            snapshot_time = VALUES(snapshot_time),
            name = VALUES(name),
            master_id = VALUES(master_id),
            country = VALUES(country),
            talkgroup = VALUES(talkgroup),
            repeatersOnly = VALUES(repeatersOnly),
            connections = VALUES(connections)
    """
    ODS_TALKGROUP_INSERT_SQL = """
        INSERT INTO ods_bm_talkgroup_all_1h
        (batch_no, snapshot_time, tg_id, name, connections, country, connection_info)
        VALUES (:batch_no, :snapshot_time, :tg_id, :name, :connections, :country, :connection_info)
        ON DUPLICATE KEY UPDATE
            snapshot_time = VALUES(snapshot_time),
            name = VALUES(name),
            connections = VALUES(connections),
            country = VALUES(country),
            connection_info = VALUES(connection_info)
    """
    ODS_RELATION_INSERT_SQL = """
        INSERT INTO ods_bm_talkgroup_device_relation_all_1h
        (batch_no, snapshot_time, tg_id, device_id, slot, relation_type, source)
        VALUES (:batch_no, :snapshot_time, :tg_id, :device_id, :slot, :relation_type, :source)
        ON DUPLICATE KEY UPDATE
            snapshot_time = VALUES(snapshot_time),
            relation_type = VALUES(relation_type),
            source = VALUES(source)
    """

    # ── MySQL DIM 表 UPSERT 设置 ────────────────────────────────────
    DIM_MASTER_UPSERT_SQL = (
        "INSERT INTO dim_bm_master (batch_no, master_id, country, address, connections) "
        "VALUES (:batch_no, :master_id, :country, :address, :connections) "
        "ON DUPLICATE KEY UPDATE batch_no=VALUES(batch_no), country=VALUES(country), "
        "address=VALUES(address), connections=VALUES(connections)"
    )
    DIM_DEVICE_UPSERT_SQL = (
        "INSERT INTO dim_bm_device (batch_no, node_id, callsign, device_type, "
        "hardware, firmware, terminal_type, country, continent, city, online, agent, "
        "tx, rx, colorcode, status_code, status_text, master_id, lat, lon, "
        "website, pep, agl, priorityDescription, description, extra) "
        "VALUES (:batch_no, :node_id, :callsign, :device_type, "
        ":hardware, :firmware, :terminal_type, :country, :continent, :city, :online, :agent, "
        ":tx, :rx, :colorcode, :status_code, :status_text, :master_id, :lat, :lon, "
        ":website, :pep, :agl, :priorityDescription, :description, :extra) "
        "ON DUPLICATE KEY UPDATE "
        "batch_no=VALUES(batch_no), callsign=VALUES(callsign), hardware=VALUES(hardware), "
        "firmware=VALUES(firmware), terminal_type=VALUES(terminal_type), country=VALUES(country), "
        "continent=VALUES(continent), city=VALUES(city), online=VALUES(online), agent=VALUES(agent), "
        "tx=VALUES(tx), rx=VALUES(rx), colorcode=VALUES(colorcode), status_code=VALUES(status_code), "
        "status_text=VALUES(status_text), master_id=VALUES(master_id), lat=VALUES(lat), lon=VALUES(lon), "
        "website=VALUES(website), pep=VALUES(pep), agl=VALUES(agl), "
        "priorityDescription=VALUES(priorityDescription), description=VALUES(description), extra=VALUES(extra)"
    )
    DIM_CLUSTER_UPSERT_SQL = (
        "INSERT INTO dim_bm_cluster (batch_no, cluster_id, name, master_id, "
        "country, talkgroup, repeatersOnly, connections) "
        "VALUES (:batch_no, :cluster_id, :name, :master_id, "
        ":country, :talkgroup, :repeatersOnly, :connections) "
        "ON DUPLICATE KEY UPDATE batch_no=VALUES(batch_no), name=VALUES(name), "
        "master_id=VALUES(master_id), country=VALUES(country), talkgroup=VALUES(talkgroup), "
        "repeatersOnly=VALUES(repeatersOnly), connections=VALUES(connections)"
    )
    DIM_TALKGROUP_UPSERT_SQL = (
        "INSERT INTO dim_bm_talkgroup (batch_no, tg_id, name, connections, country, lat, lon) "
        "VALUES (:batch_no, :tg_id, :name, :connections, :country, :lat, :lon) "
        "ON DUPLICATE KEY UPDATE batch_no=VALUES(batch_no), name=VALUES(name), "
        "connections=VALUES(connections), country=VALUES(country), "
        "lat=VALUES(lat), lon=VALUES(lon)"
    )

    def __init__(self, mysql_manager: "RelationalStorageManager") -> None:
        self.mysql_manager = mysql_manager

    # ── persist_device_master_snapshot ─────────────────────────────

    async def persist_device_master_snapshot(
        self,
        devices: list[BrandMeisterDeviceSnapshot],
        masters: list[BrandMeisterMasterSnapshot],
        count_records: list[dict],
    ) -> None:
        # ODS → MySQL: ods_bm_device_online_count_all_1h
        if count_records:
            count_rows = [
                {"batch_no": cr["batch_no"], "snapshot_time": cr["snapshot_time"],
                 "device_type": cr["device_type"], "count": cr["count"]}
                for cr in count_records
            ]
            for i in range(0, len(count_rows), self.BATCH_SIZE):
                await self.mysql_manager.execute_many(
                    self.ODS_COUNT_INSERT_SQL, count_rows[i:i + self.BATCH_SIZE],
                )

        # ODS → MySQL: ods_bm_master_all_1h
        if masters:
            master_rows = [
                {"batch_no": int(m.batch_no) if m.batch_no else 0, "snapshot_time": m.snapshot_time,
                 "master_id": m.master_id, "country": m.country, "address": m.address,
                 "connections": m.connections}
                for m in masters
            ]
            for i in range(0, len(master_rows), self.BATCH_SIZE):
                await self.mysql_manager.execute_many(
                    self.ODS_MASTER_INSERT_SQL, master_rows[i:i + self.BATCH_SIZE],
                )

        # ODS → MySQL: ods_bm_device_all_1h
        if devices:
            device_rows = [self._device_od_row(d) for d in devices]
            for i in range(0, len(device_rows), self.BATCH_SIZE):
                await self.mysql_manager.execute_many(
                    self.ODS_DEVICE_INSERT_SQL, device_rows[i:i + self.BATCH_SIZE],
                )

        # DIM → MySQL: dim_bm_master（UPSERT）
        if masters:
            master_dim_rows = [
                {"batch_no": int(m.batch_no) if m.batch_no else 0, "master_id": m.master_id,
                 "country": m.country, "address": m.address, "connections": m.connections}
                for m in masters
            ]
            for i in range(0, len(master_dim_rows), self.BATCH_SIZE):
                await self.mysql_manager.execute_many(
                    self.DIM_MASTER_UPSERT_SQL, master_dim_rows[i:i + self.BATCH_SIZE],
                )

        # DIM → MySQL: dim_bm_device（UPSERT）
        if devices:
            device_dim_rows = [self._device_dim_row(d) for d in devices]
            for i in range(0, len(device_dim_rows), self.BATCH_SIZE):
                await self.mysql_manager.execute_many(
                    self.DIM_DEVICE_UPSERT_SQL, device_dim_rows[i:i + self.BATCH_SIZE],
                )
            await self.mark_devices_offline_except([int(row["node_id"]) for row in device_dim_rows])

    async def mark_devices_offline_except(self, online_node_ids: list[int]) -> None:
        """将不在本轮设备快照中的 BM 设备标记为离线。"""
        if not online_node_ids:
            return

        placeholders = ", ".join(f":node_id_{i}" for i in range(len(online_node_ids)))
        params = {f"node_id_{i}": node_id for i, node_id in enumerate(online_node_ids)}
        sql = f"""
            UPDATE dim_bm_device
            SET online = 0
            WHERE online = 1
              AND node_id NOT IN ({placeholders})
        """
        await self.mysql_manager.execute_statement(sql, params)
        logger.info(
            "brandmeister.device_master: dim_bm_device offline marked online_devices=%s",
            len(online_node_ids),
        )

    # ── persist_cluster_snapshot ───────────────────────────────────

    async def persist_cluster_snapshot(
        self,
        clusters: list[BrandMeisterClusterSnapshot],
    ) -> None:
        if not clusters:
            return

        # ODS → MySQL: ods_bm_cluster_all_1h
        cluster_rows = [
            {"batch_no": int(c.batch_no) if c.batch_no else 0, "snapshot_time": c.snapshot_time,
             "cluster_id": c.cluster_id, "name": c.name, "master_id": c.master_id,
             "country": c.country, "talkgroup": c.talkgroup,
             "repeatersOnly": c.repeaters_only, "connections": c.connections}
            for c in clusters
        ]
        for i in range(0, len(cluster_rows), self.BATCH_SIZE):
            await self.mysql_manager.execute_many(
                self.ODS_CLUSTER_INSERT_SQL, cluster_rows[i:i + self.BATCH_SIZE],
            )

        # DIM → MySQL: dim_bm_cluster（UPSERT）
        cluster_dim_rows = [
            {"batch_no": int(c.batch_no) if c.batch_no else 0, "cluster_id": c.cluster_id,
             "name": c.name, "master_id": c.master_id, "country": c.country,
             "talkgroup": c.talkgroup, "repeatersOnly": c.repeaters_only,
             "connections": c.connections}
            for c in clusters
        ]
        for i in range(0, len(cluster_dim_rows), self.BATCH_SIZE):
            await self.mysql_manager.execute_many(
                self.DIM_CLUSTER_UPSERT_SQL, cluster_dim_rows[i:i + self.BATCH_SIZE],
            )

    # ── upsert_talkgroup_snapshots ─────────────────────────────────

    async def upsert_talkgroup_snapshot(self, talkgroup: BrandMeisterTalkgroupSnapshot) -> None:
        await self.upsert_talkgroup_snapshots([talkgroup])

    async def upsert_talkgroup_snapshots(
        self,
        talkgroups: list[BrandMeisterTalkgroupSnapshot],
        relations: list[BrandMeisterRelationSnapshot] | None = None,
    ) -> None:
        if not talkgroups:
            return

        # ODS → MySQL: ods_bm_talkgroup_all_1h
        tg_rows = [
            {"batch_no": int(tg.batch_no) if tg.batch_no else 0, "snapshot_time": tg.snapshot_time,
             "tg_id": tg.tg_id, "name": tg.name, "connections": tg.connections,
             "country": tg.country, "connection_info": "{}"}
            for tg in talkgroups
        ]
        for i in range(0, len(tg_rows), self.BATCH_SIZE):
            await self.mysql_manager.execute_many(
                self.ODS_TALKGROUP_INSERT_SQL, tg_rows[i:i + self.BATCH_SIZE],
            )

        # ODS → MySQL: ods_bm_talkgroup_device_relation_all_1h
        if relations:
            rel_rows = [
                {"batch_no": int(r.batch_no) if r.batch_no else 0,
                 "snapshot_time": self._parse_start_time(r),
                 "tg_id": r.tg_id, "device_id": r.device_id,
                 "slot": r.slot if r.slot is not None else -1,
                 "relation_type": r.relation_type, "source": r.source}
                for r in relations
            ]
            for i in range(0, len(rel_rows), self.BATCH_SIZE):
                await self.mysql_manager.execute_many(
                    self.ODS_RELATION_INSERT_SQL, rel_rows[i:i + self.BATCH_SIZE],
                )

        # DIM → MySQL: dim_bm_talkgroup（UPSERT）
        tg_dim_rows = [
            {"batch_no": int(tg.batch_no) if tg.batch_no else 0, "tg_id": tg.tg_id,
             "name": tg.name, "connections": tg.connections,
             "country": tg.country, "lat": None, "lon": None}
            for tg in talkgroups
        ]
        for i in range(0, len(tg_dim_rows), self.BATCH_SIZE):
            await self.mysql_manager.execute_many(
                self.DIM_TALKGROUP_UPSERT_SQL, tg_dim_rows[i:i + self.BATCH_SIZE],
            )

    # ── upsert_talkgroup_device_relations ──────────────────────────

    async def upsert_talkgroup_device_relations(
        self,
        relations: list[BrandMeisterRelationSnapshot],
    ) -> None:
        if not relations:
            return

        rel_rows = [
            {"batch_no": int(r.batch_no) if r.batch_no else 0,
             "snapshot_time": self._parse_start_time(r),
             "tg_id": r.tg_id, "device_id": r.device_id,
             "slot": r.slot if r.slot is not None else -1,
             "relation_type": r.relation_type, "source": r.source}
            for r in relations
        ]
        for i in range(0, len(rel_rows), self.BATCH_SIZE):
            await self.mysql_manager.execute_many(
                self.ODS_RELATION_INSERT_SQL, rel_rows[i:i + self.BATCH_SIZE],
            )

    # ── load 方法（从 MySQL 读取 ODS 数据） ──────────────────────────

    async def load_device_snapshots(self, batch_no: str) -> list[BrandMeisterDeviceSnapshot]:
        rows = await self.clickhouse_manager.query(
            """SELECT batch_no, snapshot_time, node_id, callsign, device_type, hardware, firmware,
                      terminal_type, country, city, agent, tx, rx, colorcode, status_code,
                      status_text, master_id, lat, lon, website, pep, agl,
                      priorityDescription, description, extra
               FROM ods_bm_device_all_1h
               WHERE batch_no = {batch_no:Int64}""",
            {"batch_no": int(batch_no)},
        ) or []
        return [
            BrandMeisterDeviceSnapshot(
                batch_no=str(row["batch_no"]),
                snapshot_time=row["snapshot_time"],
                node_id=int(row["node_id"]),
                callsign=str(row.get("callsign") or ""),
                device_type=int(row["device_type"]),
                hardware=str(row.get("hardware") or ""),
                firmware=str(row.get("firmware") or ""),
                terminal_type=str(row.get("terminal_type") or ""),
                country=str(row.get("country") or ""),
                city=str(row.get("city") or ""),
                agent=str(row.get("agent") or ""),
                tx=BrandMeisterMySQLRepository._float_or_none(row.get("tx")),
                rx=BrandMeisterMySQLRepository._float_or_none(row.get("rx")),
                colorcode=BrandMeisterMySQLRepository._int_or_none(row.get("colorcode")),
                status_code=BrandMeisterMySQLRepository._int_or_none(row.get("status_code")),
                status_text=str(row.get("status_text") or ""),
                master_id=BrandMeisterMySQLRepository._int_or_none(row.get("master_id")),
                lat=BrandMeisterMySQLRepository._float_or_none(row.get("lat")),
                lon=BrandMeisterMySQLRepository._float_or_none(row.get("lon")),
                website=str(row.get("website") or ""),
                pep=BrandMeisterMySQLRepository._int_or_none(row.get("pep")),
                agl=BrandMeisterMySQLRepository._int_or_none(row.get("agl")),
                priority_description=str(row.get("priorityDescription") or ""),
                description=str(row.get("description") or ""),
                extra=BrandMeisterMySQLRepository._load_json(row.get("extra"), {}),
            )
            for row in rows
        ]

    async def load_master_snapshots(self, batch_no: str) -> list[BrandMeisterMasterSnapshot]:
        rows = await self.clickhouse_manager.query(
            """SELECT batch_no, snapshot_time, master_id, country, address, connections
               FROM ods_bm_master_all_1h
               WHERE batch_no = {batch_no:Int64}""",
            {"batch_no": int(batch_no)},
        ) or []
        return [
            BrandMeisterMasterSnapshot(
                batch_no=str(row["batch_no"]),
                snapshot_time=row["snapshot_time"],
                master_id=int(row["master_id"]),
                country=str(row.get("country") or ""),
                address=str(row.get("address") or ""),
                connections=int(row.get("connections") or 0),
            )
            for row in rows
        ]

    async def load_cluster_snapshots(self, batch_no: str) -> list[BrandMeisterClusterSnapshot]:
        rows = await self.clickhouse_manager.query(
            """SELECT batch_no, snapshot_time, cluster_id, name, master_id, country,
                      talkgroup, repeatersOnly, connections
               FROM ods_bm_cluster_all_1h
               WHERE batch_no = {batch_no:Int64}""",
            {"batch_no": int(batch_no)},
        ) or []
        return [
            BrandMeisterClusterSnapshot(
                batch_no=str(row["batch_no"]),
                snapshot_time=row["snapshot_time"],
                cluster_id=int(row["cluster_id"]),
                name=str(row.get("name") or ""),
                master_id=BrandMeisterMySQLRepository._int_or_none(row.get("master_id")),
                country=str(row.get("country") or ""),
                talkgroup=BrandMeisterMySQLRepository._int_or_none(row.get("talkgroup")),
                repeaters_only=int(row.get("repeatersOnly") or 0),
                connections=int(row.get("connections") or 0),
            )
            for row in rows
        ]

    async def load_talkgroup_snapshots(self, batch_no: str) -> list[BrandMeisterTalkgroupSnapshot]:
        rows = await self.clickhouse_manager.query(
            """SELECT batch_no, snapshot_time, tg_id, name, connections, country
               FROM ods_bm_talkgroup_all_1h
               WHERE batch_no = {batch_no:Int64}""",
            {"batch_no": int(batch_no)},
        ) or []
        return [
            BrandMeisterTalkgroupSnapshot(
                batch_no=str(row["batch_no"]),
                snapshot_time=row["snapshot_time"],
                tg_id=int(row["tg_id"]),
                name=str(row.get("name") or ""),
                connections=int(row.get("connections") or 0),
                country=str(row.get("country") or ""),
            )
            for row in rows
        ]

    async def load_talkgroup_device_relations(self, batch_no: str) -> list[BrandMeisterRelationSnapshot]:
        rows = await self.clickhouse_manager.query(
            """SELECT batch_no, snapshot_time, tg_id, device_id, slot, relation_type, source
               FROM ods_bm_talkgroup_device_relation_all_1h
               WHERE batch_no = {batch_no:Int64}""",
            {"batch_no": int(batch_no)},
        ) or []
        return [
            BrandMeisterRelationSnapshot(
                relation_type=str(row.get("relation_type") or "BM_DEVICE_ACTIVE_ON_TG"),
                batch_no=str(row["batch_no"]),
                start_time=(
                    row["snapshot_time"].isoformat()
                    if hasattr(row.get("snapshot_time"), "isoformat")
                    else str(row.get("snapshot_time") or "")
                ),
                source=str(row.get("source") or "brandmeister"),
                device_id=int(row["device_id"]),
                tg_id=int(row["tg_id"]),
                slot=(
                    None
                    if row.get("slot") in (None, -1, "-1")
                    else int(row["slot"])
                ),
            )
            for row in rows
        ]

    # ── MySQL 行构建 ───────────────────────────────────────────────

    def _device_od_row(self, d: BrandMeisterDeviceSnapshot) -> dict:
        return {
            "batch_no": int(d.batch_no) if d.batch_no else 0,
            "snapshot_time": d.snapshot_time,
            "node_id": d.node_id,
            "callsign": d.callsign,
            "device_type": d.device_type,
            "hardware": d.hardware,
            "firmware": d.firmware,
            "terminal_type": d.terminal_type,
            "agent": d.agent,
            "tx": d.tx,
            "rx": d.rx,
            "colorcode": d.colorcode,
            "status_code": d.status_code,
            "status_text": d.status_text,
            "master_id": d.master_id,
            "country": d.country,
            "lat": d.lat,
            "lon": d.lon,
            "city": d.city,
            "website": d.website,
            "pep": d.pep,
            "agl": d.agl,
            "priorityDescription": d.priority_description,
            "description": d.description,
            "extra": json.dumps(d.extra, ensure_ascii=True) if d.extra else "{}",
            "connection_info": "{}",
        }

    def _device_dim_row(self, d: BrandMeisterDeviceSnapshot) -> dict:
        return {
            "batch_no": int(d.batch_no) if d.batch_no else 0,
            "node_id": d.node_id,
            "callsign": d.callsign,
            "device_type": d.device_type,
            "hardware": d.hardware,
            "firmware": d.firmware,
            "terminal_type": d.terminal_type,
            "country": self._empty_to_none(d.country),
            "continent": self._empty_to_none(d.continent),
            "city": self._empty_to_none(d.city),
            "online": d.online,
            "agent": d.agent,
            "tx": d.tx,
            "rx": d.rx,
            "colorcode": d.colorcode,
            "status_code": d.status_code,
            "status_text": d.status_text,
            "master_id": d.master_id,
            "lat": d.lat,
            "lon": d.lon,
            "website": d.website,
            "pep": d.pep,
            "agl": d.agl,
            "priorityDescription": d.priority_description,
            "description": d.description,
            "extra": json.dumps(d.extra, ensure_ascii=True) if d.extra else "{}",
        }

    # ── 静态工具 ───────────────────────────────────────────────────

    @staticmethod
    def _empty_to_none(value):
        """将空白文本归一化为 None。"""
        if value is None:
            return None
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @staticmethod
    def _parse_start_time(r: BrandMeisterRelationSnapshot) -> datetime:
        """`BrandMeisterRelationSnapshot.start_time` 是 str，转为 datetime 供 CK DateTime 列使用。"""
        if isinstance(r.start_time, datetime):
            return r.start_time
        try:
            return datetime.fromisoformat(r.start_time)
        except (TypeError, ValueError):
            return datetime.now()

    @staticmethod
    def _load_json(value, default):
        if value in (None, ""):
            return default
        if isinstance(value, (dict, list)):
            return value
        try:
            return json.loads(value)
        except (TypeError, ValueError, json.JSONDecodeError):
            return default

    @staticmethod
    def _int_or_none(value):
        if value in (None, ""):
            return None
        if isinstance(value, Decimal):
            return int(value)
        try:
            return int(value)
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _float_or_none(value):
        if value in (None, ""):
            return None
        if isinstance(value, Decimal):
            return float(value)
        try:
            return float(value)
        except (TypeError, ValueError):
            return None

    @classmethod
    def _append_batched_statement(
        cls,
        statements: list[tuple[str, dict | list[dict]]],
        query: str,
        params_list: list[dict],
    ) -> None:
        for index in range(0, len(params_list), cls.BATCH_SIZE):
            statements.append((query, params_list[index:index + cls.BATCH_SIZE]))
