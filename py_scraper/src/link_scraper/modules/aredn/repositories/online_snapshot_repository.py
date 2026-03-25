"""AREDN 在线快照任务的数据访问层。"""

import json
import logging
from typing import TYPE_CHECKING

from ..models.record import (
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
    ) -> None:
        statements: list[tuple[str, dict]] = [
            (
                """
                INSERT INTO ods_aredn_node_online_count
                (`count`, `timestamp`)
                VALUES
                (:count, :timestamp)
                """,
                {
                    "count": count_record.count,
                    "timestamp": count_record.timestamp,
                },
            )
        ]

        for record in detail_records:
            if not record.validate():
                continue
            statements.append(
                (
                    """
                    INSERT INTO ods_aredn_node_online_details
                    (name, callsign, node_details, tunnels, lat, lon, mlat, mlon,
                     gridsquare, meshrf, sysinfo, interfaces, link_info, lastseen, firstseen, batch_no)
                    VALUES
                    (:name, :callsign, :node_details, :tunnels, :lat, :lon, :mlat, :mlon,
                     :gridsquare, :meshrf, :sysinfo, :interfaces, :link_info, :lastseen, :firstseen, :batch_no)
                    ON DUPLICATE KEY UPDATE
                    callsign = VALUES(callsign),
                    node_details = VALUES(node_details),
                    tunnels = VALUES(tunnels),
                    lat = VALUES(lat),
                    lon = VALUES(lon),
                    mlat = VALUES(mlat),
                    mlon = VALUES(mlon),
                    gridsquare = VALUES(gridsquare),
                    meshrf = VALUES(meshrf),
                    sysinfo = VALUES(sysinfo),
                    interfaces = VALUES(interfaces),
                    link_info = VALUES(link_info),
                    lastseen = VALUES(lastseen),
                    firstseen = VALUES(firstseen),
                    batch_no = VALUES(batch_no)
                    """,
                    {
                        "name": record.name,
                        "callsign": record.callsign,
                        "node_details": json.dumps(record.node_details, ensure_ascii=True),
                        "tunnels": json.dumps(record.tunnels, ensure_ascii=True),
                        "lat": record.lat,
                        "lon": record.lon,
                        "mlat": record.mlat,
                        "mlon": record.mlon,
                        "gridsquare": record.gridsquare,
                        "meshrf": json.dumps(record.meshrf, ensure_ascii=True),
                        "sysinfo": json.dumps(record.sysinfo, ensure_ascii=True),
                        "interfaces": json.dumps(record.interfaces, ensure_ascii=True),
                        "link_info": json.dumps(record.link_info, ensure_ascii=True),
                        "lastseen": record.lastseen,
                        "firstseen": record.firstseen,
                        "batch_no": record.batch_no,
                    },
                )
            )

        await self.mysql_manager.execute_transaction(statements)
        logger.info(
            "aredn.online_snapshot: MySQL 快照写入完成 count=1 details=%s",
            len(detail_records),
        )

    async def replace_graph_snapshot(
        self,
        node_records: list[ArednGraphNodeRecord],
        link_records: list[ArednGraphLinkRecord],
    ) -> None:
        clear_summary = await self.neo4j_manager.execute_write(
            """
            MATCH (n:Node {node_type: 'Aredn'})
            DETACH DELETE n
            """
        )
        logger.info(
            "aredn.online_snapshot: Neo4j AREDN 历史图快照清理完成 nodes_deleted=%s relationships_deleted=%s",
            _counter_value(clear_summary, "nodes_deleted"),
            _counter_value(clear_summary, "relationships_deleted"),
        )

        if node_records:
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
                    for record in node_records
                ],
            )
            logger.info(
                "aredn.online_snapshot: Neo4j 节点同步完成 input=%s nodes_created=%s properties_set=%s",
                len(node_records),
                _counter_value(node_summary, "nodes_created"),
                _counter_value(node_summary, "properties_set"),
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
            existing_nodes = await self.neo4j_manager.execute_read(
                """
                UNWIND $unique_ids AS unique_id
                MATCH (n:Node {unique_id: unique_id})
                RETURN unique_id
                """,
                unique_ids=unique_ids,
            )
            existing_unique_ids = {record["unique_id"] for record in existing_nodes}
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
                    for record in valid_links
                ],
            )
            logger.info(
                "aredn.online_snapshot: Neo4j 关系同步完成 input=%s relationships_created=%s properties_set=%s",
                len(valid_links),
                _counter_value(link_summary, "relationships_created"),
                _counter_value(link_summary, "properties_set"),
            )
