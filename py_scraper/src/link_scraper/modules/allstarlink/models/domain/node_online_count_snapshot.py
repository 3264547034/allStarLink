"""AllStarLink 在线节点数快照领域对象。"""

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class NodeOnlineCountSnapshot:
    count: int
    timestamp: datetime
    hour_key: str
