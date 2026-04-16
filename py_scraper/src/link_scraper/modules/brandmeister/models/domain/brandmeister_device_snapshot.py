"""BrandMeister 设备快照。"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass
class BrandMeisterDeviceSnapshot:
    batch_no: str
    snapshot_time: datetime
    node_id: int
    callsign: str
    device_type: int
    hardware: str = ""
    firmware: str = ""
    terminal_type: str = ""
    country: str = ""
    continent: str = ""
    city: str = ""
    online: int = 1
    agent: str = ""
    tx: float | None = None
    rx: float | None = None
    colorcode: int | None = None
    status_code: int | None = None
    status_text: str = ""
    master_id: int | None = None
    lat: float | None = None
    lon: float | None = None
    website: str = ""
    pep: int | None = None
    agl: int | None = None
    priority_description: str = ""
    description: str = ""
    extra: dict[str, Any] = field(default_factory=dict)
