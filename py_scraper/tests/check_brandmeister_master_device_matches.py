"""Check whether realtime device samples can be found in device/byMaster responses."""

import argparse
import json
import sys
from typing import Any

import requests


SOCKET_URL = "https://api.brandmeister.network/infoService/"
BY_MASTER_URL_TEMPLATE = "https://api.brandmeister.network/v2/device/byMaster/{master}"
STATUS_TEXT = {
    0: "Not linked",
    1: "Slot 1 linked",
    2: "Slot 2 linked",
    3: "Slot 1 & 2 linked",
    4: "Linked in DMO mode",
}


def _engineio_handshake(session: requests.Session, timeout: float) -> str:
    response = session.get(
        SOCKET_URL,
        params={"EIO": 4, "transport": "polling"},
        timeout=timeout,
    )
    response.raise_for_status()

    if not response.text.startswith("0"):
        raise ValueError(f"Unexpected handshake payload: {response.text[:200]}")

    payload = json.loads(response.text[1:])
    sid = payload.get("sid")
    if not sid:
        raise ValueError("Missing sid in handshake response")
    return str(sid)


def _engineio_open_socketio(session: requests.Session, sid: str, timeout: float) -> None:
    response = session.post(
        SOCKET_URL,
        params={"EIO": 4, "transport": "polling", "sid": sid},
        data="40",
        headers={"Content-Type": "text/plain;charset=UTF-8"},
        timeout=timeout,
    )
    response.raise_for_status()

    poll = session.get(
        SOCKET_URL,
        params={"EIO": 4, "transport": "polling", "sid": sid},
        timeout=timeout,
    )
    poll.raise_for_status()
    if not poll.text.startswith("40"):
        raise ValueError(f"Unexpected socket open response: {poll.text[:200]}")


def _emit_event(
    session: requests.Session,
    sid: str,
    timeout: float,
    event_name: str,
    response_event: str,
) -> list[dict[str, Any]]:
    response = session.post(
        SOCKET_URL,
        params={"EIO": 4, "transport": "polling", "sid": sid},
        data=f'42["{event_name}",{{}}]',
        headers={"Content-Type": "text/plain;charset=UTF-8"},
        timeout=timeout,
    )
    response.raise_for_status()

    poll = session.get(
        SOCKET_URL,
        params={"EIO": 4, "transport": "polling", "sid": sid},
        timeout=timeout,
    )
    poll.raise_for_status()

    body = poll.text
    packet_start = body.find(f'42["{response_event}",')
    if packet_start == -1:
        raise ValueError(f"Unable to find {response_event!r} packet in response: {body[:300]}")

    packet = body[packet_start + 2 :]
    event_payload = json.loads(packet)
    if not isinstance(event_payload, list) or len(event_payload) != 2:
        raise ValueError(f"Unexpected {response_event!r} packet shape: {event_payload!r}")
    if event_payload[0] != response_event:
        raise ValueError(f"Unexpected event name: {event_payload[0]!r}")

    records = event_payload[1]
    if not isinstance(records, list):
        raise ValueError(f"Unexpected {response_event!r} payload type: {type(records).__name__}")
    return records


def _normalize_list_devices(
    payload: list[dict[str, Any]],
    device_type: str,
) -> list[dict[str, Any]]:
    devices: list[dict[str, Any]] = []

    for master_record in payload:
        if not isinstance(master_record, dict):
            continue
        master = str(master_record.get("master"))
        items = master_record.get("data")
        if not isinstance(items, list):
            continue

        for item in items:
            if not isinstance(item, dict):
                continue

            link = item.get("link")
            number = item.get("number")
            if number in (None, 0) or not isinstance(link, int):
                continue

            if device_type == "repeaters" and link >= 4:
                continue
            if device_type == "hotspots" and link != 4:
                continue

            devices.append(
                {
                    "device_type": device_type,
                    "number": number,
                    "callsign": item.get("name"),
                    "hardware": item.get("hardware"),
                    "firmware": item.get("firmware"),
                    "tx": item.get("frequency1"),
                    "rx": item.get("frequency2"),
                    "colorcode": item.get("color"),
                    "status": link,
                    "statusText": STATUS_TEXT.get(link, str(link)),
                    "master": master,
                    "type": item.get("type"),
                    "banner": item.get("banner"),
                    "instance": item.get("instance"),
                    "extra": item.get("extra"),
                }
            )

    return devices


def _normalize_terminals(payload: list[dict[str, Any]]) -> list[dict[str, Any]]:
    terminals: list[dict[str, Any]] = []

    for master_record in payload:
        if not isinstance(master_record, dict):
            continue
        master = str(master_record.get("master"))
        items = master_record.get("data")
        if not isinstance(items, list):
            continue

        for item in items:
            if not isinstance(item, dict):
                continue

            terminals.append(
                {
                    "device_type": "terminals",
                    "number": item.get("number"),
                    "callsign": item.get("name"),
                    "type": item.get("type"),
                    "agent": item.get("agent"),
                    "master": master,
                }
            )

    return terminals


def fetch_realtime_samples(timeout: float, sample_size: int) -> dict[str, list[dict[str, Any]]]:
    with requests.Session() as session:
        sid = _engineio_handshake(session, timeout)
        _engineio_open_socketio(session, sid, timeout)
        list_payload = _emit_event(session, sid, timeout, "getList", "list")
        terminal_payload = _emit_event(session, sid, timeout, "getTerminal", "terminal")

    return {
        "repeaters": _normalize_list_devices(list_payload, "repeaters")[:sample_size],
        "hotspots": _normalize_list_devices(list_payload, "hotspots")[:sample_size],
        "terminals": _normalize_terminals(terminal_payload)[:sample_size],
    }


def fetch_devices_by_master(
    session: requests.Session,
    master: str,
    timeout: float,
) -> list[dict[str, Any]]:
    response = session.get(
        BY_MASTER_URL_TEMPLATE.format(master=master),
        timeout=timeout,
    )
    response.raise_for_status()

    payload = response.json()
    if not isinstance(payload, list):
        raise ValueError(f"Unexpected payload type for master {master}: {type(payload).__name__}")
    return payload


def match_samples_to_master_devices(
    samples_by_type: dict[str, list[dict[str, Any]]],
    timeout: float,
) -> dict[str, Any]:
    all_samples: list[dict[str, Any]] = []
    for items in samples_by_type.values():
        all_samples.extend(items)

    master_cache: dict[str, list[dict[str, Any]]] = {}
    matches_by_type: dict[str, list[dict[str, Any]]] = {
        "repeaters": [],
        "hotspots": [],
        "terminals": [],
    }

    with requests.Session() as session:
        for sample in all_samples:
            master = sample["master"]
            if master not in master_cache:
                master_cache[master] = fetch_devices_by_master(session, master, timeout)

            devices = master_cache[master]
            matched_device = next(
                (device for device in devices if int(device.get("id", -1)) == int(sample["number"])),
                None,
            )

            matches_by_type[sample["device_type"]].append(
                {
                    "sample": sample,
                    "found": matched_device is not None,
                    "server_device": matched_device,
                    "by_master_count": len(devices),
                    "by_master_url": BY_MASTER_URL_TEMPLATE.format(master=master),
                }
            )

    summary: dict[str, Any] = {}
    for device_type, records in matches_by_type.items():
        found_records = [record for record in records if record["found"]]
        missing_records = [record for record in records if not record["found"]]
        summary[device_type] = {
            "sample_count": len(records),
            "found_count": len(found_records),
            "missing_count": len(missing_records),
            "matches": records,
        }

    return summary


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Match realtime BrandMeister samples against device/byMaster API"
    )
    parser.add_argument("--timeout", type=float, default=30.0, help="Request timeout in seconds")
    parser.add_argument(
        "--sample-size",
        type=int,
        default=10,
        help="Number of realtime samples to check for each device type",
    )
    args = parser.parse_args()

    try:
        samples_by_type = fetch_realtime_samples(args.timeout, max(0, args.sample_size))
        summary = match_samples_to_master_devices(samples_by_type, args.timeout)
    except Exception as exc:
        print(f"request_failed={exc}", file=sys.stderr)
        return 1

    result = {
        "source": "BrandMeister realtime samples vs device/byMaster",
        "socket_url": SOCKET_URL,
        "sample_size_per_type": max(0, args.sample_size),
        "results": summary,
    }
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
