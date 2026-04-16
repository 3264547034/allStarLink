"""统计 BrandMeister TalkGroup 总数。"""

import argparse
import json
import sys
from typing import Dict

import requests


DEFAULT_URL = "https://api.brandmeister.network/v2/talkgroup"


def fetch_talkgroups(url: str, timeout: float) -> Dict[str, str]:
    response = requests.get(url, timeout=timeout)
    response.raise_for_status()

    payload = response.json()
    if not isinstance(payload, dict):
        raise ValueError(f"Unexpected payload type: {type(payload).__name__}")

    normalized: Dict[str, str] = {}
    for key, value in payload.items():
        normalized[str(key)] = str(value)
    return normalized


def main() -> int:
    parser = argparse.ArgumentParser(description="Count BrandMeister talkgroups")
    parser.add_argument("--url", default=DEFAULT_URL, help="Talkgroup API URL")
    parser.add_argument("--timeout", type=float, default=30.0, help="Request timeout in seconds")
    parser.add_argument(
        "--sample-size",
        type=int,
        default=10,
        help="Number of sample talkgroups to print",
    )
    args = parser.parse_args()

    try:
        talkgroups = fetch_talkgroups(args.url, args.timeout)
    except Exception as exc:
        print(f"request_failed={exc}", file=sys.stderr)
        return 1

    sorted_items = sorted(talkgroups.items(), key=lambda item: int(item[0]))
    sample_size = max(0, args.sample_size)
    sample = [{"tg_id": tg_id, "name": name} for tg_id, name in sorted_items[:sample_size]]

    result = {
        "url": args.url,
        "talkgroup_count": len(talkgroups),
        "sample": sample,
    }
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
