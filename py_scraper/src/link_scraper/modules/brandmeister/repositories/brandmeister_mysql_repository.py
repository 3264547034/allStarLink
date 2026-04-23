"""BrandMeister MySQL repository。"""

from __future__ import annotations

import json
from decimal import Decimal
from datetime import datetime

from ..models.domain import (
    BrandMeisterClusterSnapshot,
    BrandMeisterDeviceSnapshot,
    BrandMeisterMasterSnapshot,
    BrandMeisterRelationSnapshot,
    BrandMeisterTalkgroupSnapshot,
)


class BrandMeisterMySQLRepository:
    """负责 BrandMeister MySQL 持久化。"""

    BATCH_SIZE = 500

    def __init__(self, mysql_manager) -> None:
        self.mysql_manager = mysql_manager

    async def persist_device_master_snapshot(
        self,
        devices: list[BrandMeisterDeviceSnapshot],
        masters: list[BrandMeisterMasterSnapshot],
        count_records: list[dict],
    ) -> None:
        statements: list[tuple[str, dict | list[dict]]] = [
            ("UPDATE dim_bm_device SET online = 0", {}),
        ]

        if count_records:
            self._append_batched_statement(
                statements,
                """
                INSERT INTO ods_bm_device_online_count_all_1h
                (batch_no, snapshot_time, device_type, `count`)
                VALUES
                (:batch_no, :snapshot_time, :device_type, :count)
                ON DUPLICATE KEY UPDATE
                 snapshot_time = VALUES(snapshot_time),
                 `count` = VALUES(`count`),
                 update_time = CURRENT_TIMESTAMP
                """,
                count_records,
            )

        if masters:
            self._append_batched_statement(
                statements,
                """
                INSERT INTO ods_bm_master_all_1h
                (batch_no, snapshot_time, master_id, country, address, connections)
                VALUES
                (:batch_no, :snapshot_time, :master_id, :country, :address, :connections)
                ON DUPLICATE KEY UPDATE
                 snapshot_time = VALUES(snapshot_time),
                 country = VALUES(country),
                 address = VALUES(address),
                 connections = VALUES(connections),
                 update_time = CURRENT_TIMESTAMP
                """,
                [
                    {
                        "batch_no": master.batch_no,
                        "snapshot_time": master.snapshot_time,
                        "master_id": master.master_id,
                        "country": master.country,
                        "address": master.address,
                        "connections": master.connections,
                    }
                    for master in masters
                ],
            )
            self._append_batched_statement(
                statements,
                """
                INSERT INTO dim_bm_master
                (batch_no, master_id, country, address, connections)
                VALUES
                (:batch_no, :master_id, :country, :address, :connections)
                ON DUPLICATE KEY UPDATE
                 batch_no = VALUES(batch_no),
                 country = VALUES(country),
                 address = VALUES(address),
                 connections = VALUES(connections),
                 update_time = CURRENT_TIMESTAMP
                """,
                [
                    {
                        "batch_no": master.batch_no,
                        "master_id": master.master_id,
                        "country": master.country,
                        "address": master.address,
                        "connections": master.connections,
                    }
                    for master in masters
                ],
            )

        if devices:
            self._append_batched_statement(
                statements,
                """
                INSERT INTO ods_bm_device_all_1h
                (batch_no, snapshot_time, node_id, callsign, device_type, hardware, firmware, terminal_type,
                 agent, tx, rx, colorcode, status_code, status_text, master_id, country, lat, lon, city,
                 website, pep, agl, priorityDescription, description, extra)
                VALUES
                (:batch_no, :snapshot_time, :node_id, :callsign, :device_type, :hardware, :firmware, :terminal_type,
                 :agent, :tx, :rx, :colorcode, :status_code, :status_text, :master_id, :country, :lat, :lon, :city,
                 :website, :pep, :agl, :priorityDescription, :description, :extra)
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
                 update_time = CURRENT_TIMESTAMP
                """,
                [self._device_params(device, include_snapshot=True) for device in devices],
            )
            self._append_batched_statement(
                statements,
                """
                INSERT INTO dim_bm_device
                (batch_no, node_id, callsign, device_type, hardware, firmware, terminal_type, country, continent,
                 city, online, agent, tx, rx, colorcode, status_code, status_text, master_id, lat, lon, website,
                 pep, agl, priorityDescription, description, extra)
                VALUES
                (:batch_no, :node_id, :callsign, :device_type, :hardware, :firmware, :terminal_type, :country, :continent,
                 :city, :online, :agent, :tx, :rx, :colorcode, :status_code, :status_text, :master_id, :lat, :lon, :website,
                 :pep, :agl, :priorityDescription, :description, :extra)
                ON DUPLICATE KEY UPDATE
                 batch_no = VALUES(batch_no),
                 callsign = VALUES(callsign),
                 hardware = VALUES(hardware),
                 firmware = VALUES(firmware),
                 terminal_type = VALUES(terminal_type),
                 country = VALUES(country),
                 continent = VALUES(continent),
                 city = VALUES(city),
                 online = VALUES(online),
                 agent = VALUES(agent),
                 tx = VALUES(tx),
                 rx = VALUES(rx),
                 colorcode = VALUES(colorcode),
                 status_code = VALUES(status_code),
                 status_text = VALUES(status_text),
                 master_id = VALUES(master_id),
                 lat = VALUES(lat),
                 lon = VALUES(lon),
                 website = VALUES(website),
                 pep = VALUES(pep),
                 agl = VALUES(agl),
                 priorityDescription = VALUES(priorityDescription),
                 description = VALUES(description),
                 extra = VALUES(extra),
                 update_time = CURRENT_TIMESTAMP
                """,
                [self._device_params(device, include_snapshot=False) for device in devices],
            )

        await self.mysql_manager.execute_transaction(statements)

    async def persist_cluster_snapshot(
        self,
        clusters: list[BrandMeisterClusterSnapshot],
    ) -> None:
        if not clusters:
            return

        statements: list[tuple[str, dict | list[dict]]] = []
        self._append_batched_statement(
            statements,
            """
            INSERT INTO ods_bm_cluster_all_1h
            (batch_no, snapshot_time, cluster_id, name, master_id, country, talkgroup, repeatersOnly, connections)
            VALUES
            (:batch_no, :snapshot_time, :cluster_id, :name, :master_id, :country, :talkgroup, :repeatersOnly, :connections)
            ON DUPLICATE KEY UPDATE
             snapshot_time = VALUES(snapshot_time),
             name = VALUES(name),
             master_id = VALUES(master_id),
             country = VALUES(country),
             talkgroup = VALUES(talkgroup),
             repeatersOnly = VALUES(repeatersOnly),
             connections = VALUES(connections),
             update_time = CURRENT_TIMESTAMP
            """,
            [self._cluster_params(cluster, include_snapshot=True) for cluster in clusters],
        )
        self._append_batched_statement(
            statements,
            """
            INSERT INTO dim_bm_cluster
            (batch_no, cluster_id, name, master_id, country, talkgroup, repeatersOnly, connections)
            VALUES
            (:batch_no, :cluster_id, :name, :master_id, :country, :talkgroup, :repeatersOnly, :connections)
            ON DUPLICATE KEY UPDATE
             batch_no = VALUES(batch_no),
             name = VALUES(name),
             master_id = VALUES(master_id),
             country = VALUES(country),
             talkgroup = VALUES(talkgroup),
             repeatersOnly = VALUES(repeatersOnly),
             connections = VALUES(connections),
             update_time = CURRENT_TIMESTAMP
            """,
            [self._cluster_params(cluster, include_snapshot=False) for cluster in clusters],
        )
        await self.mysql_manager.execute_transaction(statements)

    async def upsert_talkgroup_snapshot(self, talkgroup: BrandMeisterTalkgroupSnapshot) -> None:
        await self.upsert_talkgroup_snapshots([talkgroup])

    async def upsert_talkgroup_snapshots(
        self,
        talkgroups: list[BrandMeisterTalkgroupSnapshot],
        relations: list[BrandMeisterRelationSnapshot] | None = None,
    ) -> None:
        if not talkgroups:
            return

        statements: list[tuple[str, dict | list[dict]]] = []
        self._append_batched_statement(
            statements,
            """
            INSERT INTO ods_bm_talkgroup_all_1h
            (batch_no, snapshot_time, tg_id, name, connections, country, connection_info)
            VALUES
            (:batch_no, :snapshot_time, :tg_id, :name, :connections, :country, :connection_info)
            ON DUPLICATE KEY UPDATE
             snapshot_time = VALUES(snapshot_time),
             name = VALUES(name),
             connections = VALUES(connections),
             country = VALUES(country),
             connection_info = VALUES(connection_info),
             update_time = CURRENT_TIMESTAMP
            """,
            [self._talkgroup_params(talkgroup, include_snapshot=True) for talkgroup in talkgroups],
        )
        self._append_batched_statement(
            statements,
            """
            INSERT INTO dim_bm_talkgroup
            (batch_no, tg_id, name, connections, country)
            VALUES
            (:batch_no, :tg_id, :name, :connections, :country)
            ON DUPLICATE KEY UPDATE
             batch_no = VALUES(batch_no),
             name = VALUES(name),
             connections = VALUES(connections),
             country = VALUES(country),
             update_time = CURRENT_TIMESTAMP
            """,
            [self._talkgroup_params(talkgroup, include_snapshot=False) for talkgroup in talkgroups],
        )
        if relations:
            self._append_talkgroup_device_relation_statements(statements, relations)
        await self.mysql_manager.execute_transaction(statements)

    async def upsert_talkgroup_device_relations(
        self,
        relations: list[BrandMeisterRelationSnapshot],
    ) -> None:
        if not relations:
            return

        statements: list[tuple[str, dict | list[dict]]] = []
        self._append_talkgroup_device_relation_statements(statements, relations)
        await self.mysql_manager.execute_transaction(statements)

    def _append_talkgroup_device_relation_statements(
        self,
        statements: list[tuple[str, dict | list[dict]]],
        relations: list[BrandMeisterRelationSnapshot],
    ) -> None:
        self._append_batched_statement(
            statements,
            """
            INSERT INTO ods_bm_talkgroup_device_relation_all_1h
            (batch_no, snapshot_time, tg_id, device_id, slot, relation_type, source)
            VALUES
            (:batch_no, :snapshot_time, :tg_id, :device_id, :slot, :relation_type, :source)
            ON DUPLICATE KEY UPDATE
             snapshot_time = VALUES(snapshot_time),
             relation_type = VALUES(relation_type),
             source = VALUES(source),
             update_time = CURRENT_TIMESTAMP
            """,
            [self._talkgroup_device_relation_params(relation) for relation in relations],
        )

    @staticmethod
    def _device_params(device: BrandMeisterDeviceSnapshot, include_snapshot: bool) -> dict:
        params = {
            "batch_no": device.batch_no,
            "node_id": device.node_id,
            "callsign": device.callsign,
            "device_type": device.device_type,
            "hardware": device.hardware,
            "firmware": device.firmware,
            "terminal_type": device.terminal_type,
            "country": device.country,
            "continent": device.continent,
            "city": device.city,
            "online": device.online,
            "agent": device.agent,
            "tx": device.tx,
            "rx": device.rx,
            "colorcode": device.colorcode,
            "status_code": device.status_code,
            "status_text": device.status_text,
            "master_id": device.master_id,
            "lat": device.lat,
            "lon": device.lon,
            "website": device.website,
            "pep": device.pep,
            "agl": device.agl,
            "priorityDescription": device.priority_description,
            "description": device.description,
            "extra": json.dumps(device.extra, ensure_ascii=True),
        }
        if include_snapshot:
            params["snapshot_time"] = device.snapshot_time
        return params

    @staticmethod
    def _cluster_params(cluster: BrandMeisterClusterSnapshot, include_snapshot: bool) -> dict:
        params = {
            "batch_no": cluster.batch_no,
            "cluster_id": cluster.cluster_id,
            "name": cluster.name,
            "master_id": cluster.master_id,
            "country": cluster.country,
            "talkgroup": cluster.talkgroup,
            "repeatersOnly": cluster.repeaters_only,
            "connections": cluster.connections,
        }
        if include_snapshot:
            params["snapshot_time"] = cluster.snapshot_time
        return params

    @staticmethod
    def _talkgroup_params(talkgroup: BrandMeisterTalkgroupSnapshot, include_snapshot: bool) -> dict:
        params = {
            "batch_no": talkgroup.batch_no,
            "tg_id": talkgroup.tg_id,
            "name": talkgroup.name,
            "connections": talkgroup.connections,
            "country": talkgroup.country,
            "connection_info": None,
        }
        if include_snapshot:
            params["snapshot_time"] = talkgroup.snapshot_time
        return params

    @staticmethod
    def _talkgroup_device_relation_params(relation: BrandMeisterRelationSnapshot) -> dict:
        return {
            "batch_no": relation.batch_no,
            "snapshot_time": relation.start_time,
            "tg_id": relation.tg_id,
            "device_id": relation.device_id,
            "slot": relation.slot if relation.slot is not None else -1,
            "relation_type": relation.relation_type,
            "source": relation.source,
        }

    async def load_device_snapshots(self, batch_no: str) -> list[BrandMeisterDeviceSnapshot]:
        rows = await self.mysql_manager.execute_query(
            """
            SELECT batch_no, snapshot_time, node_id, callsign, device_type, hardware, firmware,
                   terminal_type, country, city, agent, tx, rx, colorcode, status_code,
                   status_text, master_id, lat, lon, website, pep, agl,
                   priorityDescription, description, extra
            FROM ods_bm_device_all_1h
            WHERE batch_no = :batch_no
            """,
            {"batch_no": batch_no},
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
        rows = await self.mysql_manager.execute_query(
            """
            SELECT batch_no, snapshot_time, master_id, country, address, connections
            FROM ods_bm_master_all_1h
            WHERE batch_no = :batch_no
            """,
            {"batch_no": batch_no},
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
        rows = await self.mysql_manager.execute_query(
            """
            SELECT batch_no, snapshot_time, cluster_id, name, master_id, country,
                   talkgroup, repeatersOnly, connections
            FROM ods_bm_cluster_all_1h
            WHERE batch_no = :batch_no
            """,
            {"batch_no": batch_no},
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
        rows = await self.mysql_manager.execute_query(
            """
            SELECT batch_no, snapshot_time, tg_id, name, connections, country
            FROM ods_bm_talkgroup_all_1h
            WHERE batch_no = :batch_no
            """,
            {"batch_no": batch_no},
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
        rows = await self.mysql_manager.execute_query(
            """
            SELECT batch_no, snapshot_time, tg_id, device_id, slot, relation_type, source
            FROM ods_bm_talkgroup_device_relation_all_1h
            WHERE batch_no = :batch_no
            """,
            {"batch_no": batch_no},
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
