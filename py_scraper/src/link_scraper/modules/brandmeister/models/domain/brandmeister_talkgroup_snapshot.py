"""BrandMeister talkgroup 快照。"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any


@dataclass
class BrandMeisterTalkgroupSnapshot:
    batch_no: str
    snapshot_time: datetime
    tg_id: int
    name: str = ""
    connections: int = 0
    country: str = ""
    connection_info: dict[str, Any] | None = None
