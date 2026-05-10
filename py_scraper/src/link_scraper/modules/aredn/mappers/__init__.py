"""AREDN 领域模型到持久化记录的转换。"""

from datetime import datetime
import logging

from ..models.domain import ArednNodeSnapshot, ArednOnlineCount
from ..models.record import (
    ArednDimDetailRecord,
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
            batch_no=int(count.batch_no) if count.batch_no else 0,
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
            connection_info=ArednRecordMapper.map_connection_info(node),
        )

    @staticmethod
    def map_dim_detail(node: ArednNodeSnapshot) -> ArednDimDetailRecord:
        node_details = node.node_details or {}
        tunnels = node.tunnels or {}
        meshrf = node.meshrf or {}
        sysinfo = node.sysinfo or {}
        interfaces = node.interfaces or []

        return ArednDimDetailRecord(
            name=node.name,
            callsign=node.callsign,
            online=1,
            lat=node.lat,
            lon=node.lon,
            mlat=node.mlat,
            mlon=node.mlon,
            gridsquare=node.gridsquare,
            country=ArednRecordMapper._as_text(node.country),
            continent=ArednRecordMapper._as_text(node.continent),
            city=ArednRecordMapper._as_text(node.city),
            lastseen=node.lastseen,
            firstseen=node.firstseen,
            device_model=ArednRecordMapper._as_text(node_details.get("model")),
            board_id=ArednRecordMapper._as_text(node_details.get("board_id")),
            hardware=ArednRecordMapper._as_text(node_details.get("hardware")),
            firmware_mfg=ArednRecordMapper._as_text(node_details.get("firmware_mfg")),
            firmware_version=ArednRecordMapper._as_text(node_details.get("firmware_version")),
            mesh_gateway=ArednRecordMapper._as_bool_int(node_details.get("mesh_gateway")),
            mesh_supernode=ArednRecordMapper._as_bool_int(node_details.get("mesh_supernode")),
            description=ArednRecordMapper._as_text(node_details.get("description")),
            active_tunnel_count=ArednRecordMapper._as_int(tunnels.get("active_tunnel_count")),
            legacy_tunnel_count=ArednRecordMapper._as_int(tunnels.get("legacy_tunnel_count")),
            wireguard_tunnel_count=ArednRecordMapper._as_int(tunnels.get("wireguard_tunnel_count")),
            rf_status=ArednRecordMapper._as_text(meshrf.get("status")),
            rf_mode=ArednRecordMapper._as_text(meshrf.get("mode")),
            uptime=ArednRecordMapper._as_text(sysinfo.get("uptime")),
            dtdlink_ip=ArednRecordMapper._extract_interface_ip(interfaces, "br-dtdlink"),
            freememory=ArednRecordMapper._as_text(sysinfo.get("freememory")),
            node_details=node_details,
            tunnels=tunnels,
            meshrf=meshrf,
            sysinfo=sysinfo,
            interfaces=interfaces,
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
                if existing:
                    existing.link_type = record.link_type
                    continue
                pair_records[pair_key] = record
        return list(pair_records.values())

    @staticmethod
    def map_connection_info(node: ArednNodeSnapshot) -> dict:
        return {
            "source": "aredn",
            "relation_type": "CONNECTED_TO",
            "subject_id": node.name,
            "batch_no": node.batch_no,
            "relations": [
                {
                    "source_id": node.name,
                    "target_id": str(info.get("hostname", "") or ""),
                    "direction": "",
                    "link_type": str(info.get("linkType", "") or ""),
                }
                for info in (node.link_info or {}).values()
                if str(info.get("hostname", "") or "")
            ],
        }

    @staticmethod
    def _normalize_node_name(name: str) -> str:
        normalized = str(name or "").strip().lower()
        if normalized.endswith(".local.mesh"):
            normalized = normalized[: -len(".local.mesh")]
        return normalized

    @staticmethod
    def _extract_interface_ip(interfaces: list[dict[str, object]], interface_name: str) -> str | None:
        for interface in interfaces:
            if interface.get("name") != interface_name:
                continue
            value = interface.get("ip")
            return ArednRecordMapper._as_text(value)
        return None

    @staticmethod
    def _as_text(value: object) -> str | None:
        if value is None:
            return None
        text = str(value).strip()
        return text or None

    @staticmethod
    def _as_int(value: object) -> int | None:
        if value is None or value == "":
            return None
        try:
            return int(value)
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _as_bool_int(value: object) -> int | None:
        if value is None or value == "":
            return None
        if isinstance(value, bool):
            return int(value)
        normalized = str(value).strip().lower()
        if normalized in {"1", "true", "yes", "y", "on"}:
            return 1
        if normalized in {"0", "false", "no", "n", "off"}:
            return 0
        return None


__all__ = ["ArednRecordMapper"]
