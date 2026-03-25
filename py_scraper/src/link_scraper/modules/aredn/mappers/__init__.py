"""AREDN 领域模型到持久化记录的转换。"""

from datetime import datetime
import logging

from ..models.domain import ArednNodeSnapshot, ArednOnlineCount
from ..models.record import (
    ArednGraphLinkRecord,
    ArednGraphNodeRecord,
    ArednOnlineCountRecord,
    ArednOnlineDetailRecord,
)

logger = logging.getLogger(__name__)


class ArednRecordMapper:
    """负责 AREDN 领域对象到持久化对象的转换。"""

    @staticmethod
    def map_online_count(count: ArednOnlineCount) -> ArednOnlineCountRecord:
        return ArednOnlineCountRecord(
            count=count.count,
            timestamp=count.timestamp,
        )

    @staticmethod
    def map_detail(node: ArednNodeSnapshot) -> ArednOnlineDetailRecord:
        return ArednOnlineDetailRecord(
            name=node.name,
            callsign=node.callsign,
            node_details=node.node_details,
            tunnels=node.tunnels,
            lat=node.lat,
            lon=node.lon,
            mlat=node.mlat,
            mlon=node.mlon,
            gridsquare=node.gridsquare,
            meshrf=node.meshrf,
            sysinfo=node.sysinfo,
            interfaces=node.interfaces,
            link_info=node.link_info,
            lastseen=node.lastseen,
            firstseen=node.firstseen,
            batch_no=int(node.batch_no),
        )

    @staticmethod
    def map_graph_node(node: ArednNodeSnapshot) -> ArednGraphNodeRecord:
        now = datetime.now().isoformat()
        return ArednGraphNodeRecord(
            unique_id=f"{node.name}_{node.batch_no}",
            active=True,
            batch_no=node.batch_no,
            callsign=node.callsign,
            name=node.name,
            connections=node.connections,
            continent=node.continent,
            country=node.country,
            city=node.city,
            lat=node.mlat if node.mlat is not None else node.lat,
            lon=node.mlon if node.mlon is not None else node.lon,
            node_type="Aredn",
            interfaces=node.interfaces,
            create_time=now,
            update_time=now,
        )

    @staticmethod
    def map_graph_links(nodes: list[ArednNodeSnapshot]) -> list[ArednGraphLinkRecord]:
        now = datetime.now().isoformat()
        current_batch = nodes[0].batch_no if nodes else ""
        name_lookup: dict[str, str] = {}
        for node in nodes:
            normalized = ArednRecordMapper._normalize_node_name(node.name)
            if not normalized:
                continue
            if normalized in name_lookup and name_lookup[normalized] != node.name:
                logger.warning(
                    "aredn.online_snapshot: 节点名归一化后冲突 normalized=%s first=%s second=%s",
                    normalized,
                    name_lookup[normalized],
                    node.name,
                )
                continue
            name_lookup[normalized] = node.name

        pair_records: dict[tuple[str, str], ArednGraphLinkRecord] = {}
        for node in nodes:
            for info in node.link_info.values():
                hostname = str(info.get("hostname", "") or "")
                normalized_hostname = ArednRecordMapper._normalize_node_name(hostname)
                target_name = name_lookup.get(normalized_hostname)
                if not target_name or target_name == node.name:
                    continue
                pair_key = tuple(
                    sorted(
                        (
                            ArednRecordMapper._normalize_node_name(node.name),
                            ArednRecordMapper._normalize_node_name(target_name),
                        )
                    )
                )
                record = ArednGraphLinkRecord(
                    src_unique_id=f"{node.name}_{current_batch}",
                    dst_unique_id=f"{target_name}_{current_batch}",
                    batch_no=current_batch,
                    link_type=str(info.get("linkType", "") or ""),
                    create_time=now,
                    update_time=now,
                )
                existing = pair_records.get(pair_key)
                if existing and existing.link_type:
                    continue
                pair_records[pair_key] = record
        return list(pair_records.values())

    @staticmethod
    def _normalize_node_name(name: str) -> str:
        normalized = str(name or "").strip().lower()
        if normalized.endswith(".local.mesh"):
            normalized = normalized[: -len(".local.mesh")]
        return normalized


__all__ = ["ArednRecordMapper"]
