"""AllStarLink payload 解析器。"""

import logging
import re
from datetime import datetime
from typing import Dict, List, Optional

from .constants import (
    CONNECTION_DIRECTION_UNKNOWN,
    CONNECTION_PREFIXES,
    CONNECTION_STATUS_ACTIVE,
    CONNECTION_STATUS_INACTIVE,
    DEFAULT_LATITUDE,
    DEFAULT_LONGITUDE,
    DEFAULT_TOTAL_KEYUPS,
    DEFAULT_TOTAL_TX_TIME,
    HARDWARE_KEYWORDS,
    HARDWARE_TYPE_EMBEDDED,
    HARDWARE_TYPE_INFRASTRUCTURE,
    HARDWARE_TYPE_PERSONAL,
    HARDWARE_TYPE_UNKNOWN,
    NODE_RANK_HUB,
    NODE_RANK_REPEATER,
    NODE_RANK_UNKNOWN,
    NODE_TYPE_ALLSTARLINK,
    NODE_TYPE_KEYWORDS,
    NODE_TYPE_OTHERS,
)
from ..models.domain import CanonicalConnection, CanonicalNode
from ..models.payload import AslNodeDetailsPayload

logger = logging.getLogger(__name__)

FALLBACK_INVALID_LATITUDE = 89.999
FALLBACK_INVALID_LONGITUDE = -179.999


class AllStarLinkParser:
    """把 AllStarLink 详情响应解析成 canonical 模型。"""

    def parse_node(self, data: Dict | AslNodeDetailsPayload) -> Optional[CanonicalNode]:
        """解析主节点信息。"""

        try:
            payload = data.raw_payload if isinstance(data, AslNodeDetailsPayload) else data
            payload = self._safe_dict(payload)
            stats = self._safe_dict(payload.get("stats"))
            stats_user_node = self._safe_dict(stats.get("user_node"))
            top_node = self._safe_dict(payload.get("node"))
            primary_node = stats_user_node or top_node
            if not primary_node:
                logger.warning("stats.user_node 和顶层 node 均不可用，无法解析节点数据")
                return None

            # 1. 主节点静态字段优先从 stats.user_node 读取，缺失时回退到顶层 node。
            # 2. 动态统计和连接关系只从 stats.data 读取，并统一做类型保护。
            # 3. 在线状态从 Node.Status 判断，无状态时保守视为离线。
            server_info = self._safe_dict(primary_node.get("server"))
            node_data = self._safe_dict(stats.get("data"))
            linked_nodes = self._safe_list(node_data.get("linkedNodes"))
            node_id_value = primary_node.get("name", "")

            node_type, node_rank, features = self._parse_node_info(
                str(primary_node.get("node_frequency", "") or "")
            )
            node_type = NODE_TYPE_ALLSTARLINK if node_id_value else NODE_TYPE_OTHERS
            tone, location_desc = self._parse_business_info(
                str(primary_node.get("node_tone", "") or "")
            )
            hardware_type = self._parse_hardware_type(str(server_info.get("SiteName", "") or ""))
            node_status = str(primary_node.get("Status", "") or "").strip().lower()
            lat, lon = self._parse_coordinates(server_info, str(node_id_value) if node_id_value else "")

            return CanonicalNode(
                node_id=str(node_id_value) if node_id_value else "",
                callsign=str(primary_node.get("callsign", "") or ""),
                frequency=primary_node.get("node_frequency"),
                source_name="allstarlink",
                node_type=node_type,
                lat=lat,
                lon=lon,
                apprptuptime=int(node_data.get("apprptuptime", 0) or 0),
                total_keyups=int(node_data.get("totalkeyups", DEFAULT_TOTAL_KEYUPS) or DEFAULT_TOTAL_KEYUPS),
                total_tx_time=int(node_data.get("totaltxtime", DEFAULT_TOTAL_TX_TIME) or DEFAULT_TOTAL_TX_TIME),
                last_seen=datetime.now(),
                active=node_status in {"up", "active", "online"},
                updated_at=datetime.now(),
                node_rank=node_rank,
                features=features,
                tone=tone,
                location_desc=location_desc,
                hardware_type=hardware_type,
                connections=len(linked_nodes),
                owner=str(primary_node.get("User_ID", "") or ""),
                affiliation=str(server_info.get("Affiliation", "") or ""),
                site_name=str(server_info.get("Server_Name", "") or ""),
                access_webtransceiver=primary_node.get("access_webtransceiver", "0") == "1",
                ip_address=str(primary_node.get("ipaddr", "") or ""),
                timezone_offset=None,
                is_nnx=primary_node.get("is_nnx", "No") == "Yes",
                history_total_keyups=0,
                history_tx_time=0,
                access_telephoneportal=primary_node.get("access_telephoneportal", "0") == "1",
                access_functionlist=primary_node.get("access_functionlist", "0") == "1",
                access_reverseautopatch=primary_node.get("access_reverseautopatch", "0") == "1",
                seqno=int(node_data.get("seqno", 0) or 0),
                timeout=int(node_data.get("timeouts", 0) or 0),
                totalexecdcommands=int(node_data.get("totalexecdcommands", 0) or 0),
            )
        except Exception as exc:
            logger.error("解析节点数据失败: %s", exc, exc_info=True)
            return None

    def parse_linked_node(self, linked_node: Dict) -> Optional[CanonicalNode]:
        """解析关联节点信息。"""

        try:
            linked_node_id = linked_node.get("name")
            if not linked_node_id:
                logger.warning("连接节点缺少 name 字段")
                return None

            is_allstarlink = "Node_ID" in linked_node
            node_type, node_rank, features = self._parse_node_info(
                str(linked_node.get("node_frequency", "") or "")
            )
            node_type = NODE_TYPE_ALLSTARLINK if linked_node_id else NODE_TYPE_OTHERS
            tone, location_desc = self._parse_business_info(
                str(linked_node.get("node_tone", "") or "")
            )

            if is_allstarlink:
                server_info = self._safe_dict(linked_node.get("server"))
                hardware_type = self._parse_hardware_type(str(server_info.get("SiteName", "") or ""))
                lat, lon = self._parse_coordinates(server_info, str(linked_node_id))
            else:
                hardware_type = HARDWARE_TYPE_UNKNOWN
                lat = DEFAULT_LATITUDE
                lon = DEFAULT_LONGITUDE

            return CanonicalNode(
                node_id=str(linked_node_id),
                callsign=str(linked_node.get("callsign", "") or ""),
                frequency=linked_node.get("node_frequency"),
                source_name="allstarlink" if is_allstarlink else "other",
                node_type=node_type,
                lat=lat,
                lon=lon,
                apprptuptime=None,
                total_keyups=None,
                total_tx_time=None,
                last_seen=datetime.now(),
                active=True,
                updated_at=datetime.now(),
                node_rank=node_rank,
                features=features,
                tone=tone,
                location_desc=location_desc,
                hardware_type=hardware_type,
                connections=None,
                record_kind="stub",
                data_completeness="partial",
            )
        except Exception as exc:
            logger.error("解析连接节点数据失败: %s", exc, exc_info=True)
            return None

    def parse_connections(
        self,
        node_id: int,
        connection_modes: str,
        linked_nodes: List[Dict],
        batch_no: Optional[str] = None,
    ) -> List[CanonicalConnection]:
        """解析节点之间的连接关系。"""

        connections: List[CanonicalConnection] = []
        try:
            connection_dict = self._parse_connection_modes(connection_modes)
            for linked_node in linked_nodes:
                target_id = linked_node.get("name")
                if not target_id:
                    continue
                status = linked_node.get("Status", CONNECTION_STATUS_INACTIVE)
                direction = connection_dict.get(str(target_id), CONNECTION_DIRECTION_UNKNOWN)
                connections.append(
                    CanonicalConnection(
                        source_id=str(node_id),
                        target_id=str(target_id),
                        status=status,
                        direction=direction,
                        last_updated=datetime.now(),
                        active=(status == CONNECTION_STATUS_ACTIVE),
                        batch_no=batch_no,
                        source_name="allstarlink",
                    )
                )
            return connections
        except Exception as exc:
            logger.error("解析连接关系失败: %s", exc, exc_info=True)
            return []

    @staticmethod
    def _safe_dict(value) -> Dict:
        """只在值为 dict 时返回原值，其他情况返回空字典。"""

        return value if isinstance(value, dict) else {}

    @staticmethod
    def _safe_list(value) -> List:
        """只在值为 list 时返回原值，其他情况返回空数组。"""

        return value if isinstance(value, list) else []

    def _parse_coordinates(self, server_info: Dict, node_id: str) -> tuple[float, float]:
        """解析节点坐标，遇到脏数据时回退到约定标记点。"""

        try:
            raw_lat = float(server_info.get("Latitude", DEFAULT_LATITUDE) or DEFAULT_LATITUDE)
            raw_lon = float(server_info.get("Logitude", DEFAULT_LONGITUDE) or DEFAULT_LONGITUDE)
        except (TypeError, ValueError):
            logger.warning(
                "解析节点坐标失败，使用脏数据标记坐标 node_id=%s raw_lat=%r raw_lon=%r fallback_lat=%s fallback_lon=%s",
                node_id,
                server_info.get("Latitude"),
                server_info.get("Logitude"),
                FALLBACK_INVALID_LATITUDE,
                FALLBACK_INVALID_LONGITUDE,
            )
            return FALLBACK_INVALID_LATITUDE, FALLBACK_INVALID_LONGITUDE

        # 1. 坐标合法时按原值入库。
        # 2. 坐标越界时不跳过整条记录，而是写入约定的脏数据标记坐标。
        # 3. 保留原始坐标日志，方便后续排查源站问题。
        if -90 <= raw_lat <= 90 and -180 <= raw_lon <= 180:
            return raw_lat, raw_lon

        logger.warning(
            "节点坐标越界，使用脏数据标记坐标 node_id=%s raw_lat=%s raw_lon=%s fallback_lat=%s fallback_lon=%s",
            node_id,
            raw_lat,
            raw_lon,
            FALLBACK_INVALID_LATITUDE,
            FALLBACK_INVALID_LONGITUDE,
        )
        return FALLBACK_INVALID_LATITUDE, FALLBACK_INVALID_LONGITUDE

    def _parse_node_info(self, frequency: str) -> tuple:
        node_type = NODE_TYPE_OTHERS
        node_rank = NODE_RANK_UNKNOWN
        features = []
        if not frequency:
            return node_type, node_rank, features
        if re.search(r"\d+\.\d+", frequency):
            node_rank = NODE_RANK_REPEATER
        elif any(keyword in frequency.upper() for keyword in NODE_TYPE_KEYWORDS[NODE_RANK_HUB]):
            node_rank = NODE_RANK_HUB
            features.append(frequency)
        return node_type, node_rank, features

    def _parse_business_info(self, tone_str: str) -> tuple:
        tone = None
        location_desc = None
        if not tone_str:
            return tone, location_desc
        try:
            if tone_str.replace(".", "", 1).isdigit():
                tone = float(tone_str)
            elif "." in tone_str and not tone_str.replace(".", "", 1).isdigit():
                location_desc = tone_str
        except (ValueError, TypeError):
            pass
        return tone, location_desc

    def _parse_hardware_type(self, site_name: str) -> str:
        if not site_name:
            return HARDWARE_TYPE_UNKNOWN
        site_name_upper = site_name.upper()
        if any(keyword in site_name_upper for keyword in HARDWARE_KEYWORDS[HARDWARE_TYPE_PERSONAL]):
            return HARDWARE_TYPE_PERSONAL
        if any(keyword in site_name_upper for keyword in HARDWARE_KEYWORDS[HARDWARE_TYPE_INFRASTRUCTURE]):
            return HARDWARE_TYPE_INFRASTRUCTURE
        if any(keyword in site_name_upper for keyword in HARDWARE_KEYWORDS[HARDWARE_TYPE_EMBEDDED]):
            return HARDWARE_TYPE_EMBEDDED
        return HARDWARE_TYPE_UNKNOWN

    def _parse_connection_modes(self, connection_modes: str) -> Dict[str, str]:
        connection_dict: Dict[str, str] = {}
        if not connection_modes:
            return connection_dict
        for item in connection_modes.split(","):
            if not item:
                continue
            prefix = item[0] if item else ""
            node_id = item[1:] if len(item) > 1 else ""
            if node_id:
                connection_dict[node_id] = CONNECTION_PREFIXES.get(prefix, CONNECTION_DIRECTION_UNKNOWN)
        return connection_dict
