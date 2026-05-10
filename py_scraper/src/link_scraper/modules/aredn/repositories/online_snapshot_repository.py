"""AREDN 在线快照任务的数据访问层。"""

import json
import logging
from datetime import datetime
from typing import TYPE_CHECKING

from ..models.record import (
    ArednDimDetailRecord,
    ArednGraphLinkRecord,
    ArednGraphNodeRecord,
    ArednOnlineCountRecord,
    ArednOnlineDetailRecord,
)

if TYPE_CHECKING:
    from ....database.mysql_manager import RelationalStorageManager
    from ....database.neo4j_manager import GraphStorageManager

logger = logging.getLogger(__name__)


def _counter_value(summary, field: str) -> int:
    if not summary or not getattr(summary, "counters", None):
        return 0
    return int(getattr(summary.counters, field, 0) or 0)


class ArednOnlineSnapshotRepository:
    """负责 AREDN 在线快照的 MySQL 与 Neo4j 持久化。"""

    GRAPH_NODE_BATCH_SIZE = 500
    GRAPH_LINK_BATCH_SIZE = 1000
    BATCH_SIZE = 500

    # dim_aredn_node_detail MySQL 列（id 自增、create_time/update_time 自动）
    AREDN_DIM_COLUMNS = [
        "name", "callsign", "online", "lat", "lon", "mlat", "mlon",
        "gridsquare", "country", "continent", "city", "lastseen", "firstseen",
        "device_model", "board_id", "hardware", "firmware_mfg", "firmware_version",
        "mesh_gateway", "mesh_supernode", "description", "active_tunnel_count",
        "legacy_tunnel_count", "wireguard_tunnel_count", "rf_status", "rf_mode",
        "uptime", "dtdlink_ip", "freememory", "node_details", "tunnels", "meshrf",
        "sysinfo", "interfaces", "batch_no",
    ]

    # dim_aredn_node_detail UPSERT SQL（以 name 为唯一键）
    _DIM_COLS_STR = ", ".join(AREDN_DIM_COLUMNS)
    _DIM_PLACEHOLDERS = ", ".join(f":{col}" for col in AREDN_DIM_COLUMNS)
    _DIM_UPSERT_SQL = (
        f"INSERT INTO dim_aredn_node_detail ({_DIM_COLS_STR}) "
        f"VALUES ({_DIM_PLACEHOLDERS}) "
        f"ON DUPLICATE KEY UPDATE "
        + ", ".join(f"{col}=VALUES({col})" for col in AREDN_DIM_COLUMNS)
    )

    def __init__(
        self,
        mysql_manager: "RelationalStorageManager",
        neo4j_manager: "GraphStorageManager",
    ) -> None:
        self.mysql_manager = mysql_manager
        self.neo4j_manager = neo4j_manager

    async def persist_mysql_snapshot(
        self,
        count_record: ArednOnlineCountRecord,
        detail_records: list[ArednOnlineDetailRecord],
        dim_records: list[ArednDimDetailRecord],
    ) -> None:
        # 1. MySQL: ods_aredn_node_online_count（UPSERT，以 batch_no 唯一键）
        count_sql = """
            INSERT IGNORE INTO ods_aredn_node_online_count (count, timestamp, batch_no)
            VALUES (:count, :timestamp, :batch_no)
        """
        await self.mysql_manager.execute_many(count_sql, [{
            "count": count_record.count,
            "timestamp": count_record.timestamp,
            "batch_no": count_record.batch_no,
        }])

        # 2. MySQL: ods_aredn_node_online_details (批量插入)
        if detail_records:
            detail_params = []
            for record in detail_records:
                if not record.validate():
                    continue
                detail_params.append({
                    "name": record.name,
                    "callsign": record.callsign,
                    "node_details": json.dumps(record.node_details, ensure_ascii=True) if record.node_details else "{}",
                    "tunnels": json.dumps(record.tunnels, ensure_ascii=True) if record.tunnels else "{}",
                    "lat": record.lat,
                    "lon": record.lon,
                    "mlat": record.mlat,
                    "mlon": record.mlon,
                    "gridsquare": record.gridsquare,
                    "meshrf": json.dumps(record.meshrf, ensure_ascii=True) if record.meshrf else "{}",
                    "sysinfo": json.dumps(record.sysinfo, ensure_ascii=True) if record.sysinfo else "{}",
                    "interfaces": json.dumps(record.interfaces, ensure_ascii=True) if record.interfaces else "[]",
                    "link_info": json.dumps(record.link_info, ensure_ascii=True) if record.link_info else "{}",
                    "lastseen": record.lastseen,
                    "firstseen": record.firstseen,
                    "batch_no": record.batch_no,
                    "connection_info": json.dumps(record.connection_info, ensure_ascii=True) if record.connection_info else "{}",
                })

            if detail_params:
                detail_sql = """
                    INSERT IGNORE INTO ods_aredn_node_online_details
                    (name, callsign, node_details, tunnels, lat, lon, mlat, mlon, gridsquare,
                     meshrf, sysinfo, interfaces, link_info, lastseen, firstseen, batch_no, connection_info)
                    VALUES (:name, :callsign, :node_details, :tunnels, :lat, :lon, :mlat, :mlon, :gridsquare,
                            :meshrf, :sysinfo, :interfaces, :link_info, :lastseen, :firstseen, :batch_no, :connection_info)
                """
                for i in range(0, len(detail_params), self.BATCH_SIZE):
                    batch = detail_params[i:i + self.BATCH_SIZE]
                    await self.mysql_manager.execute_many(detail_sql, batch)

        # 3. MySQL: dim_aredn_node_detail（UPSERT，以 name 唯一键）
        dim_params = []
        for record in dim_records:
            if not record.validate():
                continue
            dim_params.append({
                "name": record.name,
                "callsign": record.callsign,
                "online": record.online,
                "lat": record.lat,
                "lon": record.lon,
                "mlat": record.mlat,
                "mlon": record.mlon,
                "gridsquare": record.gridsquare,
                "country": record.country,
                "continent": record.continent,
                "city": record.city,
                "lastseen": record.lastseen,
                "firstseen": record.firstseen,
                "device_model": record.device_model,
                "board_id": record.board_id,
                "hardware": record.hardware,
                "firmware_mfg": record.firmware_mfg,
                "firmware_version": record.firmware_version,
                "mesh_gateway": record.mesh_gateway,
                "mesh_supernode": record.mesh_supernode,
                "description": record.description,
                "active_tunnel_count": record.active_tunnel_count,
                "legacy_tunnel_count": record.legacy_tunnel_count,
                "wireguard_tunnel_count": record.wireguard_tunnel_count,
                "rf_status": record.rf_status,
                "rf_mode": record.rf_mode,
                "uptime": record.uptime,
                "dtdlink_ip": record.dtdlink_ip,
                "freememory": record.freememory,
                "node_details": json.dumps(record.node_details, ensure_ascii=True) if record.node_details else "{}",
                "tunnels": json.dumps(record.tunnels, ensure_ascii=True) if record.tunnels else "{}",
                "meshrf": json.dumps(record.meshrf, ensure_ascii=True) if record.meshrf else "{}",
                "sysinfo": json.dumps(record.sysinfo, ensure_ascii=True) if record.sysinfo else "{}",
                "interfaces": json.dumps(record.interfaces, ensure_ascii=True) if record.interfaces else "[]",
                "batch_no": record.batch_no,
            })
        for i in range(0, len(dim_params), self.BATCH_SIZE):
            batch = dim_params[i:i + self.BATCH_SIZE]
            await self.mysql_manager.execute_many(self._DIM_UPSERT_SQL, batch)
        if dim_params:
            await self.mark_nodes_offline_except([str(params["name"]) for params in dim_params])
        logger.info(
            "aredn.online_snapshot: 持久化完成 ODS->MySQL count=1 details=%s DIM->MySQL dim=%s",
            len(detail_records),
            len(dim_records),
        )

    async def mark_nodes_offline_except(self, online_names: list[str]) -> None:
        """将不在本轮在线快照中的 AREDN 节点标记为离线。"""
        if not online_names:
            return

        placeholders = ", ".join(f":name_{i}" for i in range(len(online_names)))
        params = {f"name_{i}": name for i, name in enumerate(online_names)}
        sql = f"""
            UPDATE dim_aredn_node_detail
            SET online = 0
            WHERE online = 1
              AND name NOT IN ({placeholders})
        """
        await self.mysql_manager.execute_statement(sql, params)
        logger.info(
            "aredn.online_snapshot: dim_aredn_node_detail offline marked online_nodes=%s",
            len(online_names),
        )

    async def persist_graph_snapshot(
        self,
        node_records: list[ArednGraphNodeRecord],
        link_records: list[ArednGraphLinkRecord],
    ) -> None:
        if node_records:
            nodes_created = 0
            properties_set = 0
            for batch in self._chunks(node_records, self.GRAPH_NODE_BATCH_SIZE):
                node_summary = await self.neo4j_manager.execute_write(
                """
                UNWIND $nodes AS node
                MERGE (n:Node {unique_id: node.unique_id})
                SET n.active = node.active,
                    n.batch_no = node.batch_no,
                    n.callsign = node.callsign,
                    n.name = node.name,
                    n.connections = node.connections,
                    n.continent = node.continent,
                    n.country = node.country,
                    n.city = node.city,
                    n.lat = node.lat,
                    n.lon = node.lon,
                    n.node_type = node.node_type,
                    n.interfaces = node.interfaces,
                    n.create_time = node.create_time,
                    n.update_time = node.update_time
                """,
                    nodes=[
                        {
                            "unique_id": record.unique_id,
                            "active": record.active,
                            "batch_no": record.batch_no,
                            "callsign": record.callsign,
                            "name": record.name,
                            "connections": record.connections,
                            "continent": record.continent,
                            "country": record.country,
                            "city": record.city,
                            "lat": record.lat,
                            "lon": record.lon,
                            "node_type": record.node_type,
                            "interfaces": json.dumps(record.interfaces, ensure_ascii=True),
                            "create_time": record.create_time,
                            "update_time": record.update_time,
                        }
                        for record in batch
                    ],
                )
                nodes_created += _counter_value(node_summary, "nodes_created")
                properties_set += _counter_value(node_summary, "properties_set")
            logger.info(
                "aredn.online_snapshot: Neo4j 节点同步完成 input=%s nodes_created=%s properties_set=%s",
                len(node_records),
                nodes_created,
                properties_set,
            )

        if link_records:
            unique_ids = sorted(
                {
                    record.src_unique_id
                    for record in link_records
                }
                | {
                    record.dst_unique_id
                    for record in link_records
                }
            )
            existing_unique_ids: set[str] = set()
            for batch in self._chunks(unique_ids, self.GRAPH_NODE_BATCH_SIZE):
                existing_nodes = await self.neo4j_manager.execute_read(
                    """
                    UNWIND $unique_ids AS unique_id
                    MATCH (n:Node {unique_id: unique_id})
                    RETURN unique_id
                    """,
                    unique_ids=batch,
                )
                existing_unique_ids.update(record["unique_id"] for record in existing_nodes)
            valid_links: list[ArednGraphLinkRecord] = []
            missing_src: list[str] = []
            missing_dst: list[str] = []
            for record in link_records:
                src_exists = record.src_unique_id in existing_unique_ids
                dst_exists = record.dst_unique_id in existing_unique_ids
                if not src_exists:
                    missing_src.append(record.src_unique_id)
                if not dst_exists:
                    missing_dst.append(record.dst_unique_id)
                if src_exists and dst_exists:
                    valid_links.append(record)

            if missing_src or missing_dst:
                logger.warning(
                    "aredn.online_snapshot: Neo4j 关系端点未命中 missing_src=%s missing_dst=%s sample_src=%s sample_dst=%s",
                    len(set(missing_src)),
                    len(set(missing_dst)),
                    sorted(set(missing_src))[:5],
                    sorted(set(missing_dst))[:5],
                )

            if not valid_links:
                logger.warning("aredn.online_snapshot: Neo4j 关系同步跳过，所有关系端点均未命中")
                return

            relationships_created = 0
            relationship_properties_set = 0
            for batch in self._chunks(valid_links, self.GRAPH_LINK_BATCH_SIZE):
                link_summary = await self.neo4j_manager.execute_write(
                    """
                    UNWIND $links AS link
                    MATCH (src:Node {unique_id: link.src_unique_id})
                    MATCH (dst:Node {unique_id: link.dst_unique_id})
                    MERGE (src)-[r:CONNECTED_TO]->(dst)
                    SET r.batch_no = link.batch_no,
                        r.linkType = link.link_type,
                        r.create_time = link.create_time,
                        r.update_time = link.update_time
                    """,
                    links=[
                        {
                            "src_unique_id": record.src_unique_id,
                            "dst_unique_id": record.dst_unique_id,
                            "batch_no": record.batch_no,
                            "link_type": record.link_type,
                            "create_time": record.create_time,
                            "update_time": record.update_time,
                        }
                        for record in batch
                    ],
                )
                relationships_created += _counter_value(link_summary, "relationships_created")
                relationship_properties_set += _counter_value(link_summary, "properties_set")
            logger.info(
                "aredn.online_snapshot: Neo4j 关系同步完成 input=%s relationships_created=%s properties_set=%s",
                len(valid_links),
                relationships_created,
                relationship_properties_set,
            )

    @staticmethod
    def _chunks(items, batch_size: int):
        for index in range(0, len(items), batch_size):
            yield items[index:index + batch_size]
