"""BrandMeister 响应解析器。"""

from __future__ import annotations

from typing import Any

from ..utils import resolve_cluster_country, resolve_talkgroup_country, standardize_status

DEVICE_TYPE_TO_CODE = {
    "repeater": 1,
    "hotspot": 2,
    "terminal": 3,
}


class BrandMeisterParser:
    """把 BrandMeister 原始响应归一化。"""

    def parse_realtime_list_devices(
        self,
        payload: list[dict[str, Any]],
        device_kind: str,
    ) -> list[dict[str, Any]]:
        devices: list[dict[str, Any]] = []
        for master_record in payload:
            if not isinstance(master_record, dict):
                continue
            master_id = _to_int(master_record.get("master"))
            items = master_record.get("data")
            if not isinstance(items, list):
                continue

            for item in items:
                if not isinstance(item, dict):
                    continue

                link = _to_int(item.get("link"))
                number = _to_int(item.get("number"))
                if not number or link is None:
                    continue
                if device_kind == "repeater" and link >= 4:
                    continue
                if device_kind == "hotspot" and link != 4:
                    continue

                status_code, status_text = standardize_status(link, item.get("statusText"))
                devices.append(
                    {
                        "node_id": number,
                        "callsign": _to_str(item.get("name")),
                        "device_type": DEVICE_TYPE_TO_CODE[device_kind],
                        "hardware": _to_str(item.get("hardware")),
                        "firmware": _to_str(item.get("firmware")),
                        "terminal_type": "",
                        "agent": "",
                        "tx": _to_float(item.get("frequency1")),
                        "rx": _to_float(item.get("frequency2")),
                        "colorcode": _to_int(item.get("color")),
                        "status_code": status_code,
                        "status_text": status_text,
                        "master_id": master_id,
                        "extra": {
                            "type": _to_str(item.get("type")),
                            "banner": _to_str(item.get("banner")),
                            "instance": _to_str(item.get("instance")),
                            "raw_extra": _to_str(item.get("extra")),
                        },
                    }
                )
        return devices

    def parse_realtime_terminals(self, payload: list[dict[str, Any]]) -> list[dict[str, Any]]:
        terminals: list[dict[str, Any]] = []
        for master_record in payload:
            if not isinstance(master_record, dict):
                continue
            master_id = _to_int(master_record.get("master"))
            items = master_record.get("data")
            if not isinstance(items, list):
                continue

            for item in items:
                if not isinstance(item, dict):
                    continue
                node_id = _to_int(item.get("number"))
                if not node_id:
                    continue
                terminals.append(
                    {
                        "node_id": node_id,
                        "callsign": _to_str(item.get("name")),
                        "device_type": DEVICE_TYPE_TO_CODE["terminal"],
                        "hardware": "",
                        "firmware": "",
                        "terminal_type": _to_str(item.get("type")),
                        "agent": _to_str(item.get("agent")),
                        "tx": None,
                        "rx": None,
                        "colorcode": None,
                        "status_code": None,
                        "status_text": "",
                        "master_id": master_id,
                        "extra": {},
                    }
                )
        return terminals

    def parse_master(self, payload: dict[str, Any]) -> dict[str, Any] | None:
        master_id = _to_int(payload.get("id"))
        if master_id is None:
            return None
        return {
            "master_id": master_id,
            "country": _to_str(payload.get("country")).upper(),
            "address": _to_str(payload.get("address")),
        }

    def parse_device_detail(self, payload: dict[str, Any]) -> dict[str, Any] | None:
        node_id = _to_int(payload.get("id"))
        if node_id is None:
            return None
        status_code, status_text = standardize_status(payload.get("status"), payload.get("statusText"))
        return {
            "node_id": node_id,
            "callsign": _to_str(payload.get("callsign")),
            "hardware": _to_str(payload.get("hardware")),
            "firmware": _to_str(payload.get("firmware")),
            "tx": _to_float(payload.get("tx")),
            "rx": _to_float(payload.get("rx")),
            "colorcode": _to_int(payload.get("colorcode")),
            "status_code": status_code,
            "status_text": status_text,
            "master_id": _to_int(payload.get("lastKnownMaster")),
            "lat": _to_float(payload.get("lat")),
            "lon": _to_float(payload.get("lng") or payload.get("lon")),
            "city": _to_str(payload.get("city")),
            "website": _to_str(payload.get("website")),
            "pep": _to_int(payload.get("pep")),
            "agl": _to_int(payload.get("agl")),
            "priority_description": _to_str(payload.get("priorityDescription")),
            "description": _to_str(payload.get("description")),
        }

    def parse_cluster(self, payload: dict[str, Any]) -> dict[str, Any] | None:
        cluster_id = _to_int(payload.get("id") or payload.get("clusterid"))
        if cluster_id is None:
            return None
        members = payload.get("members")
        if isinstance(members, list):
            connections = len(members)
        else:
            connections = _to_int(payload.get("connections") or members) or 0

        return {
            "cluster_id": cluster_id,
            "name": _to_str(payload.get("clusterName") or payload.get("name")),
            "master_id": _to_int(payload.get("masterId") or payload.get("master_id")),
            "country": resolve_cluster_country(cluster_id),
            "talkgroup": _to_int(payload.get("talkgroup") or payload.get("clustertg")),
            "repeaters_only": 1 if bool(payload.get("repeatersOnly")) else 0,
            "connections": connections,
        }

    def parse_talkgroup(self, tg_id: str, name: str) -> dict[str, Any] | None:
        talkgroup_id = _to_int(tg_id)
        if talkgroup_id is None:
            return None
        return {
            "tg_id": talkgroup_id,
            "name": _to_str(name),
            "country": resolve_talkgroup_country(talkgroup_id),
        }

    def parse_talkgroup_device(self, payload: dict[str, Any]) -> dict[str, Any] | None:
        device_id = _to_int(payload.get("id"))
        if device_id is None:
            return None
        return {
            "device_id": device_id,
            "callsign": _to_str(payload.get("callsign")),
            "slot": _to_int(payload.get("slot")),
        }


def _to_int(value: Any) -> int | None:
    try:
        if value is None or value == "":
            return None
        return int(value)
    except (TypeError, ValueError):
        return None


def _to_float(value: Any) -> float | None:
    try:
        if value is None or value == "":
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def _to_str(value: Any) -> str:
    if value is None:
        return ""
    return str(value)
