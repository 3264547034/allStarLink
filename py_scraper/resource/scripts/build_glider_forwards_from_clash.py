#!/usr/bin/env python3
"""Build glider forwards.conf from a Clash subscription YAML."""

from __future__ import annotations

import argparse
import base64
import sys
import urllib.parse
import urllib.request
from pathlib import Path

SUPPORTED_TYPES = {"ss", "vmess", "trojan", "http", "socks5"}
INFO_NODE_KEYWORDS = (
    "剩余流量",
    "距离下次重置",
    "套餐到期",
    "官网",
    "过滤",
    "订阅",
    "流量",
    "重置",
    "到期",
    "traffic",
    "expire",
    "remaining",
    "reset",
    "website",
    "official",
)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Convert Clash subscription YAML proxies to glider forward lines.",
    )
    parser.add_argument("--url", required=True, help="Clash subscription URL")
    parser.add_argument(
        "--output",
        default="/opt/glider/forwards.conf",
        help="Output forwards.conf path",
    )
    parser.add_argument(
        "--include-types",
        default="ss,vmess,trojan,http,socks5",
        help="Comma separated proxy types to include",
    )
    parser.add_argument("--timeout", type=int, default=30, help="Download timeout seconds")
    args = parser.parse_args()

    include_types = {
        item.strip().lower()
        for item in args.include_types.split(",")
        if item.strip()
    }

    payload = download_text(args.url, args.timeout)
    data = load_yaml(payload)
    if not isinstance(data, dict):
        raise ValueError("Subscription is not a Clash YAML object")

    proxies = data.get("proxies") or []
    if not isinstance(proxies, list):
        raise ValueError("Clash YAML field `proxies` is not a list")

    forwards: list[tuple[str, str]] = []
    seen_forwards: set[str] = set()
    skipped: list[tuple[str, str, str]] = []

    for proxy in proxies:
        if not isinstance(proxy, dict):
            continue

        proxy_type = str(proxy.get("type") or "").lower()
        name = str(proxy.get("name") or "")

        if is_info_node(name):
            skipped.append((name, proxy_type, "subscription info node"))
            continue

        if proxy_type not in SUPPORTED_TYPES or proxy_type not in include_types:
            skipped.append((name, proxy_type, "unsupported type"))
            continue

        try:
            forward = build_forward(proxy_type, proxy)
        except Exception as exc:
            skipped.append((name, proxy_type, str(exc)))
            continue

        if forward in seen_forwards:
            skipped.append((name, proxy_type, "duplicate forward"))
            continue

        seen_forwards.add(forward)
        forwards.append((name, forward))

    if not forwards:
        raise RuntimeError("No compatible proxy nodes were converted")

    write_forwards(Path(args.output), forwards, skipped)
    print(f"wrote {len(forwards)} forwards to {args.output}")
    print_skipped(skipped)
    return 0


def download_text(url: str, timeout: int) -> str:
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "glider-clash-converter/1.0"},
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        body = response.read()

    text = body.decode("utf-8", errors="ignore").strip()
    if looks_like_clash_yaml(text):
        return text

    try:
        decoded = base64.b64decode(text + "===")
        decoded_text = decoded.decode("utf-8", errors="ignore").strip()
        if looks_like_clash_yaml(decoded_text):
            return decoded_text
    except Exception:
        pass

    return text


def load_yaml(payload: str):
    try:
        import yaml
    except ImportError as exc:
        raise RuntimeError("Missing dependency: PyYAML. Install with: pip install pyyaml") from exc
    return yaml.safe_load(payload)


def looks_like_clash_yaml(text: str) -> bool:
    return any(
        marker in text
        for marker in (
            "proxies:",
            "proxy-groups:",
            "proxy-providers:",
            "mixed-port:",
            "rules:",
        )
    )


def write_forwards(
    output: Path,
    forwards: list[tuple[str, str]],
    skipped: list[tuple[str, str, str]],
) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Generated from Clash subscription. Do not edit manually.",
        f"# total={len(forwards)} skipped={len(skipped)}",
        "",
    ]

    for name, forward in forwards:
        safe_name = name.replace("\n", " ").replace("\r", " ")
        lines.append(f"# {safe_name}")
        lines.append(f"forward={forward}")

    output.write_text("\n".join(lines) + "\n", encoding="utf-8")


def print_skipped(skipped: list[tuple[str, str, str]]) -> None:
    if not skipped:
        return

    print(f"skipped {len(skipped)} nodes:")
    for name, proxy_type, reason in skipped[:30]:
        print(f"  - {name} [{proxy_type}]: {reason}")
    if len(skipped) > 30:
        print(f"  ... {len(skipped) - 30} more")


def build_forward(proxy_type: str, proxy: dict) -> str:
    if proxy_type == "ss":
        return build_ss(proxy)
    if proxy_type == "vmess":
        return build_vmess(proxy)
    if proxy_type == "trojan":
        return build_trojan(proxy)
    if proxy_type == "http":
        return build_http(proxy)
    if proxy_type == "socks5":
        return build_socks5(proxy)
    raise ValueError(f"unsupported type: {proxy_type}")


def build_ss(proxy: dict) -> str:
    server = format_host(required(proxy, "server"))
    port = required(proxy, "port")
    cipher = required(proxy, "cipher")
    password = required(proxy, "password")
    userinfo = urllib.parse.quote(f"{cipher}:{password}", safe="")
    return f"ss://{userinfo}@{server}:{port}"


def build_vmess(proxy: dict) -> str:
    server = format_host(required(proxy, "server"))
    port = required(proxy, "port")
    uuid = required(proxy, "uuid")
    alter_id = proxy.get("alterId", proxy.get("alter-id", 0))
    cipher = proxy.get("cipher", "auto")
    network = proxy.get("network")
    tls = proxy.get("tls")
    servername = proxy.get("servername") or proxy.get("sni")

    query = {
        "alterID": str(alter_id),
        "security": str(cipher),
    }
    if network:
        query["network"] = str(network)
    if tls:
        query["tls"] = "true"
    if servername:
        query["servername"] = str(servername)

    return f"vmess://{uuid}@{server}:{port}?{urllib.parse.urlencode(query)}"


def build_trojan(proxy: dict) -> str:
    server = format_host(required(proxy, "server"))
    port = required(proxy, "port")
    password = required(proxy, "password")
    sni = proxy.get("sni") or proxy.get("servername")
    query = urllib.parse.urlencode({"sni": sni}) if sni else ""
    suffix = f"?{query}" if query else ""
    return f"trojan://{urllib.parse.quote(str(password), safe='')}@{server}:{port}{suffix}"


def build_http(proxy: dict) -> str:
    server = format_host(required(proxy, "server"))
    port = required(proxy, "port")
    username = proxy.get("username")
    password = proxy.get("password")
    userinfo = build_userinfo(username, password)
    return f"http://{userinfo}{server}:{port}"


def build_socks5(proxy: dict) -> str:
    server = format_host(required(proxy, "server"))
    port = required(proxy, "port")
    username = proxy.get("username")
    password = proxy.get("password")
    userinfo = build_userinfo(username, password)
    return f"socks5://{userinfo}{server}:{port}"


def build_userinfo(username, password) -> str:
    if not username:
        return ""
    value = urllib.parse.quote(str(username), safe="")
    if password:
        value += ":" + urllib.parse.quote(str(password), safe="")
    return value + "@"


def required(proxy: dict, key: str) -> str:
    value = proxy.get(key)
    if value in (None, ""):
        raise ValueError(f"missing `{key}`")
    return str(value)


def is_info_node(name: str) -> bool:
    normalized = name.strip().lower()
    return any(keyword in normalized for keyword in INFO_NODE_KEYWORDS)


def format_host(host: str) -> str:
    normalized = host.strip()
    if ":" in normalized and not normalized.startswith("[") and not normalized.endswith("]"):
        return f"[{normalized}]"
    return normalized


if __name__ == "__main__":
    raise SystemExit(main())
