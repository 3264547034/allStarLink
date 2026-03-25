"""AREDN 节点快照领域模型。"""

from dataclasses import dataclass
from typing import Any


@dataclass
class ArednNodeSnapshot:
    name: str
    callsign: str
    node_details: dict[str, Any]
    tunnels: dict[str, Any]
    lat: float | None
    lon: float | None
    mlat: float | None
    mlon: float | None
    latitude: float | None
    longitude: float | None
    gridsquare: str
    meshrf: dict[str, Any]
    sysinfo: dict[str, Any]
    interfaces: list[dict[str, Any]]
    link_info: dict[str, dict[str, Any]]
    lastseen: int | None
    firstseen: int | None
    connections: int
    batch_no: str
    continent: str = ""
    country: str = ""
    city: str = ""
