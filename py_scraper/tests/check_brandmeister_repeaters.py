"""Fetch BrandMeister repeaters using the same realtime source as the web page."""

import argparse
import json
import sys
from typing import Any

import requests


SOCKET_URL = "https://api.brandmeister.network/infoService/"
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


def _emit_get_list(session: requests.Session, sid: str, timeout: float) -> list[dict[str, Any]]:
    response = session.post(
        SOCKET_URL,
        params={"EIO": 4, "transport": "polling", "sid": sid},
        data='42["getList",{}]',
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
    packet_start = body.find('42["list",')
    if packet_start == -1:
        raise ValueError(f"Unable to find list packet in response: {body[:300]}")

    packet = body[packet_start + 2 :]
    event_payload = json.loads(packet)
    if not isinstance(event_payload, list) or len(event_payload) != 2:
        raise ValueError(f"Unexpected list packet shape: {event_payload!r}")
    if event_payload[0] != "list":
        raise ValueError(f"Unexpected event name: {event_payload[0]!r}")

    records = event_payload[1]
    if not isinstance(records, list):
        raise ValueError(f"Unexpected list payload type: {type(records).__name__}")
    return records


def fetch_repeaters(timeout: float) -> list[dict[str, Any]]:
    with requests.Session() as session:
        sid = _engineio_handshake(session, timeout)
        _engineio_open_socketio(session, sid, timeout)
        payload = _emit_get_list(session, sid, timeout)

    repeaters: list[dict[str, Any]] = []
    for master_record in payload:
        if not isinstance(master_record, dict):
            continue
        master = master_record.get("master")
        devices = master_record.get("data")
        if not isinstance(devices, list):
            continue

        for item in devices:
            if not isinstance(item, dict):
                continue
            link = item.get("link")
            number = item.get("number")
            if number in (None, 0):
                continue
            if not isinstance(link, int) or link >= 4:
                continue

            repeaters.append(
                {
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
    return repeaters


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Fetch BrandMeister repeaters using the web page realtime source"
    )
    parser.add_argument("--timeout", type=float, default=30.0, help="Request timeout in seconds")
    parser.add_argument(
        "--sample-size",
        type=int,
        default=10,
        help="Number of repeater rows to print",
    )
    args = parser.parse_args()

    try:
        repeaters = fetch_repeaters(args.timeout)
    except Exception as exc:
        print(f"request_failed={exc}", file=sys.stderr)
        return 1

    sample_size = max(0, args.sample_size)
    result = {
        "source": "BrandMeister repeaters page realtime list",
        "socket_url": SOCKET_URL,
        "repeater_count": len(repeaters),
        "sample": repeaters[:sample_size],
    }
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
