"""BrandMeister master 快照。"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass
class BrandMeisterMasterSnapshot:
    batch_no: str
    snapshot_time: datetime
    master_id: int
    country: str = ""
    address: str = ""
    connections: int = 0
