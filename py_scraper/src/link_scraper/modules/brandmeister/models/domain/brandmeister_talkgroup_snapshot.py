"""BrandMeister talkgroup 快照。"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass
class BrandMeisterTalkgroupSnapshot:
    batch_no: str
    snapshot_time: datetime
    tg_id: int
    name: str = ""
    connections: int = 0
    country: str = ""
