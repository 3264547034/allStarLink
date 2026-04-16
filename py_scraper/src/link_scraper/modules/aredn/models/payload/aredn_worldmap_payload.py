"""AREDN worldmap 聚合快照 payload。"""

from dataclasses import dataclass
from datetime import datetime
from typing import Any


@dataclass(frozen=True)
class ArednWorldMapNodePayload:
    """AREDN worldmap 单节点 payload。"""

    raw_data: dict[str, Any]
    name: str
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

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "ArednWorldMapNodePayload":
        return cls(
            raw_data=payload,
            name=str(payload.get("node", "") or ""),
            node_details=payload.get("node_details", {}) if isinstance(payload.get("node_details"), dict) else {},
            tunnels=payload.get("tunnels", {}) if isinstance(payload.get("tunnels"), dict) else {},
            lat=_safe_float(payload.get("lat")),
            lon=_safe_float(payload.get("lon")),
            mlat=_safe_float(payload.get("mlat")),
            mlon=_safe_float(payload.get("mlon")),
            gridsquare=str(payload.get("gridsquare", "") or payload.get("grid_square", "") or ""),
            meshrf=payload.get("meshrf", {}) if isinstance(payload.get("meshrf"), dict) else {},
            sysinfo=payload.get("sysinfo", {}) if isinstance(payload.get("sysinfo"), dict) else {},
            interfaces=payload.get("interfaces", []) if isinstance(payload.get("interfaces"), list) else [],
            link_info=payload.get("link_info", {}) if isinstance(payload.get("link_info"), dict) else {},
            lastseen=_safe_int(payload.get("lastseen")),
            firstseen=_safe_int(payload.get("firstseen")),
        )


@dataclass(frozen=True)
class ArednWorldMapPayload:
    """AREDN worldmap 聚合响应。"""

    version: str
    generated_at: datetime
    nodes: list[ArednWorldMapNodePayload]
    raw_payload: dict[str, Any]

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "ArednWorldMapPayload":
        raw_nodes = payload.get("nodeInfo", [])
        nodes: list[ArednWorldMapNodePayload] = []
        if isinstance(raw_nodes, list):
            for item in raw_nodes:
                data = item.get("data", item) if isinstance(item, dict) else {}
                if isinstance(data, dict):
                    nodes.append(ArednWorldMapNodePayload.from_dict(data))

        raw_date = payload.get("date")
        generated_at = datetime.fromtimestamp(raw_date / 1000) if isinstance(raw_date, (int, float)) else datetime.now()

        return cls(
            version=str(payload.get("version", "")),
            generated_at=generated_at,
            nodes=nodes,
            raw_payload=payload,
        )


def _safe_float(value: Any) -> float | None:
    try:
        if value in (None, ""):
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def _safe_int(value: Any) -> int | None:
    try:
        if value in (None, ""):
            return None
        return int(value)
    except (TypeError, ValueError):
        return None
