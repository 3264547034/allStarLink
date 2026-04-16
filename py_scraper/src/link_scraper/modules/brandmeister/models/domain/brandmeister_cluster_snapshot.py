"""BrandMeister cluster 快照。"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass
class BrandMeisterClusterSnapshot:
    batch_no: str
    snapshot_time: datetime
    cluster_id: int
    name: str = ""
    master_id: int | None = None
    country: str = ""
    talkgroup: int | None = None
    repeaters_only: int = 0
    connections: int = 0
