"""AREDN 节点名中的呼号提取。"""


def extract_callsign(name: str) -> str:
    normalized = (name or "").strip()
    if not normalized:
        return ""
    if "-" not in normalized:
        return normalized
    return normalized.split("-", 1)[0].strip()
