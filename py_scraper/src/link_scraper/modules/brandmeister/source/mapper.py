"""BrandMeister mapper。"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from ..models.domain import (
    BrandMeisterClusterSnapshot,
    BrandMeisterDeviceSnapshot,
    BrandMeisterMasterSnapshot,
    BrandMeisterRelationSnapshot,
    BrandMeisterTalkgroupSnapshot,
)
from .parser import BrandMeisterParser


class BrandMeisterMapper:
    """把 BrandMeister 原始数据映射成领域对象。"""

    def __init__(self, parser: BrandMeisterParser | None = None) -> None:
        self.parser = parser or BrandMeisterParser()

    def map_realtime_devices(
        self,
        list_payload: list[dict[str, Any]],
        terminal_payload: list[dict[str, Any]],
        batch_no: str,
        snapshot_time: datetime,
    ) -> list[BrandMeisterDeviceSnapshot]:
        devices = (
            self.parser.parse_realtime_list_devices(list_payload, "repeater")
            + self.parser.parse_realtime_list_devices(list_payload, "hotspot")
            + self.parser.parse_realtime_terminals(terminal_payload)
        )
        return [
            BrandMeisterDeviceSnapshot(
                batch_no=batch_no,
                snapshot_time=snapshot_time,
                node_id=raw["node_id"],
                callsign=raw["callsign"],
                device_type=raw["device_type"],
                hardware=raw["hardware"],
                firmware=raw["firmware"],
                terminal_type=raw["terminal_type"],
                agent=raw["agent"],
                tx=raw["tx"],
                rx=raw["rx"],
                colorcode=raw["colorcode"],
                status_code=raw["status_code"],
                status_text=raw["status_text"],
                master_id=raw["master_id"],
                extra=raw["extra"],
            )
            for raw in devices
        ]

    def merge_device_details(
        self,
        devices: list[BrandMeisterDeviceSnapshot],
        detail_payloads: list[dict[str, Any]],
    ) -> list[BrandMeisterDeviceSnapshot]:
        details_by_id = {}
        for payload in detail_payloads:
            parsed = self.parser.parse_device_detail(payload)
            if parsed:
                details_by_id[parsed["node_id"]] = parsed

        for device in devices:
            detail = details_by_id.get(device.node_id)
            if not detail:
                continue
            device.callsign = detail["callsign"] or device.callsign
            device.hardware = detail["hardware"] or device.hardware
            device.firmware = detail["firmware"] or device.firmware
            device.tx = detail["tx"]
            device.rx = detail["rx"]
            device.colorcode = detail["colorcode"]
            device.status_code = detail["status_code"]
            device.status_text = detail["status_text"]
            device.master_id = detail["master_id"] or device.master_id
            device.lat = detail["lat"]
            device.lon = detail["lon"]
            device.city = detail["city"]
            device.website = detail["website"]
            device.pep = detail["pep"]
            device.agl = detail["agl"]
            device.priority_description = detail["priority_description"]
            device.description = detail["description"]
        return devices

    def map_masters(
        self,
        payload: list[dict[str, Any]],
        batch_no: str,
        snapshot_time: datetime,
        connections_by_master: dict[int, int] | None = None,
    ) -> list[BrandMeisterMasterSnapshot]:
        snapshots: list[BrandMeisterMasterSnapshot] = []
        for item in payload:
            parsed = self.parser.parse_master(item)
            if not parsed:
                continue
            snapshots.append(
                BrandMeisterMasterSnapshot(
                    batch_no=batch_no,
                    snapshot_time=snapshot_time,
                    master_id=parsed["master_id"],
                    country=parsed["country"],
                    address=parsed["address"],
                    connections=(connections_by_master or {}).get(parsed["master_id"], 0),
                )
            )
        return snapshots

    def map_clusters(
        self,
        payload: list[dict[str, Any]],
        batch_no: str,
        snapshot_time: datetime,
    ) -> list[BrandMeisterClusterSnapshot]:
        snapshots: list[BrandMeisterClusterSnapshot] = []
        for item in payload:
            parsed = self.parser.parse_cluster(item)
            if not parsed:
                continue
            snapshots.append(
                BrandMeisterClusterSnapshot(
                    batch_no=batch_no,
                    snapshot_time=snapshot_time,
                    cluster_id=parsed["cluster_id"],
                    name=parsed["name"],
                    master_id=parsed["master_id"],
                    country=parsed["country"],
                    talkgroup=parsed["talkgroup"],
                    repeaters_only=parsed["repeaters_only"],
                    connections=parsed["connections"],
                )
            )
        return snapshots

    def map_talkgroup(
        self,
        tg_id: str,
        name: str,
        batch_no: str,
        snapshot_time: datetime,
        connections: int,
    ) -> BrandMeisterTalkgroupSnapshot | None:
        parsed = self.parser.parse_talkgroup(tg_id, name)
        if not parsed:
            return None
        return BrandMeisterTalkgroupSnapshot(
            batch_no=batch_no,
            snapshot_time=snapshot_time,
            tg_id=parsed["tg_id"],
            name=parsed["name"],
            connections=connections,
            country=parsed["country"],
        )

    def map_device_master_relations(
        self,
        devices: list[BrandMeisterDeviceSnapshot],
    ) -> list[BrandMeisterRelationSnapshot]:
        relations: list[BrandMeisterRelationSnapshot] = []
        for device in devices:
            if device.master_id is None:
                continue
            relations.append(
                BrandMeisterRelationSnapshot(
                    relation_type="BM_DEVICE_ON_MASTER",
                    batch_no=device.batch_no,
                    start_time=device.snapshot_time.isoformat(),
                    device_type=device.device_type,
                    device_id=device.node_id,
                    master_id=device.master_id,
                )
            )
        return relations

    def map_cluster_master_relations(
        self,
        clusters: list[BrandMeisterClusterSnapshot],
    ) -> list[BrandMeisterRelationSnapshot]:
        relations: list[BrandMeisterRelationSnapshot] = []
        for cluster in clusters:
            if cluster.master_id is None:
                continue
            relations.append(
                BrandMeisterRelationSnapshot(
                    relation_type="BM_CLUSTER_ON_MASTER",
                    batch_no=cluster.batch_no,
                    start_time=cluster.snapshot_time.isoformat(),
                    cluster_id=cluster.cluster_id,
                    master_id=cluster.master_id,
                )
            )
        return relations

    def map_talkgroup_relations(
        self,
        talkgroup: BrandMeisterTalkgroupSnapshot,
        devices_payload: list[dict[str, Any]],
    ) -> list[BrandMeisterRelationSnapshot]:
        relations: list[BrandMeisterRelationSnapshot] = []
        for item in devices_payload:
            parsed = self.parser.parse_talkgroup_device(item)
            if not parsed:
                continue
            relations.append(
                BrandMeisterRelationSnapshot(
                    relation_type="BM_DEVICE_ACTIVE_ON_TG",
                    batch_no=talkgroup.batch_no,
                    start_time=talkgroup.snapshot_time.isoformat(),
                    device_id=parsed["device_id"],
                    tg_id=talkgroup.tg_id,
                    slot=parsed["slot"],
                )
            )
        return relations
