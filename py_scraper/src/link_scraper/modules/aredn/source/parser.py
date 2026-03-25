"""AREDN 原始数据解析器。"""

from typing import Any, Dict, List, Optional

from ..models.payload import ArednWorldMapNodePayload
from ..utils.callsign import extract_callsign


class ArednParser:
    """把 AREDN 聚合节点 payload 解析成业务可用字段。"""

    def parse_node(self, data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        if not data:
            return None
        return data

    def parse_linked_node(self, linked_node: Dict[str, Any]) -> Optional[Any]:
        return linked_node or None

    def parse_connections(
        self,
        node_id: int,
        connection_modes: str,
        linked_nodes: List[Dict[str, Any]],
        batch_no: Optional[str] = None,
    ) -> List[Any]:
        return linked_nodes

    def parse_worldmap_node(self, payload: ArednWorldMapNodePayload) -> dict[str, Any]:
        effective_lat = payload.mlat if payload.mlat is not None else payload.lat
        effective_lon = payload.mlon if payload.mlon is not None else payload.lon
        link_items = payload.link_info if isinstance(payload.link_info, dict) else {}
        return {
            "name": payload.name,
            "callsign": extract_callsign(payload.name),
            "node_details": payload.node_details,
            "tunnels": payload.tunnels,
            "lat": payload.lat,
            "lon": payload.lon,
            "mlat": payload.mlat,
            "mlon": payload.mlon,
            "latitude": effective_lat,
            "longitude": effective_lon,
            "gridsquare": payload.gridsquare,
            "meshrf": payload.meshrf,
            "sysinfo": payload.sysinfo,
            "interfaces": payload.interfaces,
            "link_info": link_items,
            "lastseen": payload.lastseen,
            "firstseen": payload.firstseen,
            "connections": len(link_items),
        }
