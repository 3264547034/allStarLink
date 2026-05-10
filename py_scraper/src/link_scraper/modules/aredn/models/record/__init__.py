"""AREDN 持久化记录模型。"""

from dataclasses import dataclass
from datetime import datetime
from typing import Any


@dataclass
class ArednOnlineCountRecord:
    count: int
    timestamp: datetime
    batch_no: int = 0


@dataclass
class ArednOnlineDetailRecord:
    name: str
    callsign: str
    node_details: dict[str, Any]
    tunnels: dict[str, Any]
    lat: float | None
    lon: float | None
    mlat: float | None
    mlon: float | None
    gridsquare: str
    meshrf: dict[str, Any]
    sysinfo: dict[str, Any]
    interfaces: list[dict[str, Any]]
    link_info: dict[str, dict[str, Any]]
    lastseen: int | None
    firstseen: int | None
    batch_no: int
    connection_info: dict[str, Any] | None = None

    def validate(self) -> bool:
        return bool(self.name)


@dataclass
class ArednDimDetailRecord:
    name: str
    callsign: str
    online: int
    lat: float | None
    lon: float | None
    mlat: float | None
    mlon: float | None
    gridsquare: str
    country: str | None
    continent: str | None
    city: str | None
    lastseen: int | None
    firstseen: int | None
    device_model: str | None
    board_id: str | None
    hardware: str | None
    firmware_mfg: str | None
    firmware_version: str | None
    mesh_gateway: int | None
    mesh_supernode: int | None
    description: str | None
    active_tunnel_count: int | None
    legacy_tunnel_count: int | None
    wireguard_tunnel_count: int | None
    rf_status: str | None
    rf_mode: str | None
    uptime: str | None
    dtdlink_ip: str | None
    freememory: str | None
    node_details: dict[str, Any]
    tunnels: dict[str, Any]
    meshrf: dict[str, Any]
    sysinfo: dict[str, Any]
    interfaces: list[dict[str, Any]]
    batch_no: int

    def validate(self) -> bool:
        return bool(self.name)


@dataclass
class ArednGraphNodeRecord:
    unique_id: str
    active: bool
    batch_no: str
    callsign: str
    name: str
    connections: int
    continent: str
    country: str
    city: str
    lat: float | None
    lon: float | None
    node_type: str
    interfaces: list[dict[str, Any]]
    create_time: str
    update_time: str


@dataclass
class ArednGraphLinkRecord:
    src_unique_id: str
    dst_unique_id: str
    batch_no: str
    link_type: str
    create_time: str
    update_time: str


__all__ = [
    "ArednOnlineCountRecord",
    "ArednOnlineDetailRecord",
    "ArednDimDetailRecord",
    "ArednGraphNodeRecord",
    "ArednGraphLinkRecord",
]
