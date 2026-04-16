"""AllStarLink 在线节点列表明细领域对象。"""

from dataclasses import dataclass


@dataclass(frozen=True)
class NodeOnlineListItem:
    node_id: int
    batch_no: str
    callsign: str
    frequency: str
    tone: str
    location: str
    country: str
    site_name: str
    affiliation: str
    connections: int
    latitude: float | None = None
    longitude: float | None = None
    geo_country_code: str = ""
    continent: str = ""
    city: str = ""
