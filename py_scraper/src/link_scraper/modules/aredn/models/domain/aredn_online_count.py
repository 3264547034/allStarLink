"""AREDN 在线节点统计领域模型。"""

from dataclasses import dataclass
from datetime import datetime


@dataclass
class ArednOnlineCount:
    count: int
    timestamp: datetime
    batch_no: str = ""
