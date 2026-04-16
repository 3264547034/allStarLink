"""AREDN payload 到领域对象的映射。"""

from datetime import datetime
from typing import Any, Dict, List

from ..models.domain import ArednNodeSnapshot, ArednOnlineCount
from ..models.payload import ArednWorldMapPayload
from .parser import ArednParser


class ArednMapper:
    """负责把 AREDN 聚合快照转换成领域对象。"""

    def __init__(self, parser: ArednParser | None = None) -> None:
        self.parser = parser or ArednParser()

    def map_node_list(self, payload: Any) -> List[Dict[str, Any]]:
        if not isinstance(payload, ArednWorldMapPayload):
            return []
        return [self.parser.parse_worldmap_node(node) for node in payload.nodes]

    def map_node_detail(self, payload: Any, batch_no: str | None = None):
        return None

    def map_online_count(
        self,
        payload: ArednWorldMapPayload,
        captured_at: datetime | None = None,
    ) -> ArednOnlineCount:
        return ArednOnlineCount(
            count=len(payload.nodes),
            timestamp=captured_at or datetime.now(),
        )

    def map_snapshot(self, payload: ArednWorldMapPayload, batch_no: str) -> list[ArednNodeSnapshot]:
        nodes: list[ArednNodeSnapshot] = []
        for node_payload in payload.nodes:
            parsed = self.parser.parse_worldmap_node(node_payload)
            nodes.append(
                ArednNodeSnapshot(
                    name=parsed["name"],
                    callsign=parsed["callsign"],
                    node_details=parsed["node_details"],
                    tunnels=parsed["tunnels"],
                    lat=parsed["lat"],
                    lon=parsed["lon"],
                    mlat=parsed["mlat"],
                    mlon=parsed["mlon"],
                    latitude=parsed["latitude"],
                    longitude=parsed["longitude"],
                    gridsquare=parsed["gridsquare"],
                    meshrf=parsed["meshrf"],
                    sysinfo=parsed["sysinfo"],
                    interfaces=parsed["interfaces"],
                    link_info=parsed["link_info"],
                    lastseen=parsed["lastseen"],
                    firstseen=parsed["firstseen"],
                    connections=parsed["connections"],
                    batch_no=batch_no,
                )
            )
        return nodes
