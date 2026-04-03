"""BrandMeister 图关系快照。"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class BrandMeisterRelationSnapshot:
    relation_type: str
    batch_no: str
    start_time: str
    source: str = "brandmeister"
    device_type: int | None = None
    device_id: int | None = None
    master_id: int | None = None
    cluster_id: int | None = None
    tg_id: int | None = None
    slot: int | None = None
