"""AREDN payload 到领域对象的映射。"""

from datetime import datetime
from typing import Any, Dict, List

from ..models.domain import ArednNodeSnapshot, ArednOnlineCount
from ..models.payload import ArednWorldMapPayload
from .parser import ArednParser


class ArednMapper:
    """负责把 AREDN 聚合快照转换成领域对象。"""

    def __init__(self, parser: ArednParser | None = None) -> None:
        self.parser = parser or ArednParser()

    def map_node_list(self, payload: Any) -> List[Dict[str, Any]]:
        """把节点列表响应转换成队列可消费数据。

        Args:
            payload: AREDN 世界地图 payload

        Returns:
            节点信息字典列表
        """
        if not isinstance(payload, ArednWorldMapPayload):
            return []
        return [self.parser.parse_worldmap_node(node) for node in payload.nodes]

    def map_node_detail(self, payload: Any, batch_no: str | None = None):
        """把节点详情响应转换成业务聚合对象（Protocol 占位符）。

        AREDN 数据源不需要此方法，仅为满足 SourceMapper Protocol 接口约束。
        AREDN 使用 map_snapshot() 直接处理聚合快照。

        Args:
            payload: 节点详情原始响应
            batch_no: 批次号

        Returns:
            None（不支持）
        """
        return None

    def map_online_count(
        self,
        payload: ArednWorldMapPayload,
        captured_at: datetime | None = None,
        batch_no: str = "",
    ) -> ArednOnlineCount:
        """把聚合快照转换成在线节点统计。

        Args:
            payload: AREDN 世界地图 payload
            captured_at: 采集时间戳，默认为当前时间
            batch_no: 批次号

        Returns:
            在线节点统计对象
        """
        return ArednOnlineCount(
            count=len(payload.nodes),
            timestamp=captured_at or datetime.now(),
            batch_no=batch_no,
        )

    def map_snapshot(self, payload: ArednWorldMapPayload, batch_no: str) -> list[ArednNodeSnapshot]:
        """把 AREDN 聚合快照转换成领域模型列表。

        解析世界地图 payload 中的所有节点，转换为 ArednNodeSnapshot 领域对象。

        Args:
            payload: AREDN 世界地图 payload
            batch_no: 批次号

        Returns:
            AREDN 节点快照领域模型列表
        """
        nodes: list[ArednNodeSnapshot] = []
        for node_payload in payload.nodes:
            parsed = self.parser.parse_worldmap_node(node_payload)
            nodes.append(
                ArednNodeSnapshot(
                    name=parsed["name"],
                    callsign=parsed["callsign"],
                    node_details=parsed["node_details"],
                    tunnels=parsed["tunnels"],
                    lat=parsed["lat"],
                    lon=parsed["lon"],
                    mlat=parsed["mlat"],
                    mlon=parsed["mlon"],
                    latitude=parsed["latitude"],
                    longitude=parsed["longitude"],
                    gridsquare=parsed["gridsquare"],
                    meshrf=parsed["meshrf"],
                    sysinfo=parsed["sysinfo"],
                    interfaces=parsed["interfaces"],
                    link_info=parsed["link_info"],
                    lastseen=parsed["lastseen"],
                    firstseen=parsed["firstseen"],
                    connections=parsed["connections"],
                    batch_no=batch_no,
                )
            )
        return nodes
