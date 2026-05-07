"""AREDN 原始数据解析器。"""

from typing import Any, Dict, List, Optional

from ..models.payload import ArednWorldMapNodePayload
from ..utils.callsign import extract_callsign


class ArednParser:
    """把 AREDN 聚合节点 payload 解析成业务可用字段。"""

    def parse_node(self, data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """解析主节点对象（Protocol 占位符）。

        AREDN 数据源不需要此方法，仅为满足 SourceParser Protocol 接口约束。
        AREDN 使用 parse_worldmap_node() 直接解析聚合快照。

        Args:
            data: 节点原始数据

        Returns:
            原始数据（无处理）
        """
        if not data:
            return None
        return data

    def parse_linked_node(self, linked_node: Dict[str, Any]) -> Optional[Any]:
        """解析关联节点对象（Protocol 占位符）。

        AREDN 数据源不需要此方法，仅为满足 SourceParser Protocol 接口约束。
        AREDN 的连接关系通过 link_info 字段直接获取。

        Args:
            linked_node: 关联节点原始数据

        Returns:
            原始数据或 None
        """
        return linked_node or None

    def parse_connections(
        self,
        node_id: int,
        connection_modes: str,
        linked_nodes: List[Dict[str, Any]],
        batch_no: Optional[str] = None,
    ) -> List[Any]:
        """解析连接关系对象（Protocol 占位符）。

        AREDN 数据源不需要此方法，仅为满足 SourceParser Protocol 接口约束。
        AREDN 的连接关系在 parse_worldmap_node() 中通过 link_info 处理。

        Args:
            node_id: 节点 ID
            connection_modes: 连接模式
            linked_nodes: 关联节点列表
            batch_no: 批次号

        Returns:
            原始关联节点列表（无处理）
        """
        return linked_nodes

    def parse_worldmap_node(self, payload: ArednWorldMapNodePayload) -> dict[str, Any]:
        """解析 AREDN 世界地图节点 payload。

        从 AREDN 聚合快照中提取节点信息，包括位置、连接、设备信息等。
        优先使用手动设置的坐标（mlat/mlon），回退到自动坐标（lat/lon）。

        Args:
            payload: AREDN 世界地图节点 payload

        Returns:
            包含节点完整信息的字典，包括：
            - name: 节点名称
            - callsign: 呼号
            - latitude/longitude: 有效坐标
            - link_info: 连接信息
            - connections: 连接数量
            - 其他设备和网络信息
        """
        effective_lat = payload.mlat if payload.mlat is not None else payload.lat
        effective_lon = payload.mlon if payload.mlon is not None else payload.lon
        link_items = payload.link_info if isinstance(payload.link_info, dict) else {}
        return {
            "name": payload.name,
            "callsign": extract_callsign(payload.name),
            "node_details": payload.node_details,
            "tunnels": payload.tunnels,
            "lat": payload.lat,
            "lon": payload.lon,
            "mlat": payload.mlat,
            "mlon": payload.mlon,
            "latitude": effective_lat,
            "longitude": effective_lon,
            "gridsquare": payload.gridsquare,
            "meshrf": payload.meshrf,
            "sysinfo": payload.sysinfo,
            "interfaces": payload.interfaces,
            "link_info": link_items,
            "lastseen": payload.lastseen,
            "firstseen": payload.firstseen,
            "connections": len(link_items),
        }
