"""`node_topology` 任务的数据访问实现。"""

from dataclasses import dataclass
from datetime import datetime
import json
import logging
from typing import TYPE_CHECKING, List

from ..mappers import DimNodeMapper, GraphMapper, OdsMapper
from ..models.domain import CanonicalNodeBundle
from ..models.record import GraphConnectionRecord, GraphNodeRecord, OdsNodeDetailRecord

if TYPE_CHECKING:
    from ....database.mysql_manager import RelationalStorageManager
    from ....database.neo4j_manager import GraphStorageManager
    from ..models.record import DimNodeRecord

logger = logging.getLogger(__name__)


def _counter_value(summary, field: str) -> int:
    if not summary or not getattr(summary, "counters", None):
        return 0
    return int(getattr(summary.counters, field, 0) or 0)


class NodeTopologyGraphRepository:
    """封装 `node_topology` 任务的图写入语义。"""

    NODE_BATCH_SIZE = 500
    RELATION_BATCH_SIZE = 1000

    def __init__(self, neo4j_manager: "GraphStorageManager") -> None:
        self.neo4j_manager = neo4j_manager

    async def upsert_node(
        self,
        node: GraphNodeRecord,
        preserve_counters: bool = False,
        preserve_uptime: bool = False,
    ) -> None:
        if not node.validate():
            logger.warning("图节点 record 校验失败，跳过更新: %s", node.node_id)
            return

        unique_id = node.unique_id
        properties = node.to_properties()

        if preserve_counters:
            create_properties = properties.copy()
            match_properties = properties.copy()
            match_properties.pop("total_keyups", None)
            match_properties.pop("total_tx_time", None)
            if preserve_uptime:
                match_properties.pop("apprptuptime", None)
            summary = await self.neo4j_manager.execute_write(
                """
                MERGE (n:Node {unique_id: $unique_id})
                ON CREATE SET n = $create_properties
                ON MATCH SET n += $match_properties
                """,
                unique_id=unique_id,
                create_properties=create_properties,
                match_properties=match_properties,
            )
            return

        if preserve_uptime:
            create_properties = properties.copy()
            match_properties = properties.copy()
            match_properties.pop("apprptuptime", None)
            summary = await self.neo4j_manager.execute_write(
                """
                MERGE (n:Node {unique_id: $unique_id})
                ON CREATE SET n = $create_properties
                ON MATCH SET n += $match_properties
                """,
                unique_id=unique_id,
                create_properties=create_properties,
                match_properties=match_properties,
            )
            return

        summary = await self.neo4j_manager.execute_write(
            """
            MERGE (n:Node {unique_id: $unique_id})
            ON CREATE SET n = $properties
            ON MATCH SET n = $properties
            """,
            unique_id=unique_id,
            properties=properties,
        )

    async def upsert_nodes(self, nodes: List[GraphNodeRecord]) -> None:
        valid_nodes = [node for node in nodes if node.validate()]
        for batch in self._chunks(valid_nodes, self.NODE_BATCH_SIZE):
            await self.neo4j_manager.execute_write(
                """
                UNWIND $nodes AS node
                MERGE (n:Node {unique_id: node.unique_id})
                ON CREATE SET n = node.properties
                ON MATCH SET n = node.properties
                """,
                nodes=[
                    {
                        "unique_id": node.unique_id,
                        "properties": node.to_properties(),
                    }
                    for node in batch
                ],
            )

    async def upsert_topology_batch(self, connections: List[GraphConnectionRecord]) -> None:
        valid_connections = [conn for conn in connections if conn.validate()]
        current_time = datetime.now().isoformat()
        for batch in self._chunks(valid_connections, self.RELATION_BATCH_SIZE):
            await self.neo4j_manager.execute_write(
                """
                UNWIND $connections AS conn
                MATCH (src:Node {unique_id: conn.src_unique_id})
                MATCH (dst:Node {unique_id: conn.dst_unique_id})
                MERGE (src)-[r:CONNECTED_TO]-(dst)
                SET r.status = conn.status,
                    r.direction = conn.direction,
                    r.last_updated = $last_updated,
                    r.active = conn.active,
                    r.batch_no = conn.batch_no
                """,
                connections=[
                    {
                        "src_unique_id": conn.src_unique_id,
                        "dst_unique_id": conn.dst_unique_id,
                        "status": conn.status,
                        "direction": conn.direction,
                        "active": conn.active,
                        "batch_no": conn.batch_no,
                    }
                    for conn in batch
                ],
                last_updated=current_time,
            )

    async def upsert_topology(self, node_id: str, connections: List[GraphConnectionRecord]) -> None:
        valid_connections = [conn for conn in connections if conn.validate()]
        if not valid_connections:
            logger.warning("节点 %s 没有有效的连接关系", node_id)
            return

        current_time = datetime.now().isoformat()
        connection_pairs = [(conn.src_unique_id, conn.dst_unique_id, conn) for conn in valid_connections]
        existing_connections = await self.neo4j_manager.execute_read(
            """
            UNWIND $pairs AS pair
            MATCH (a:Node {unique_id: pair.src_unique_id})-[r:CONNECTED_TO]-(b:Node {unique_id: pair.dst_unique_id})
            RETURN pair.src_unique_id AS src_unique_id,
                   pair.dst_unique_id AS dst_unique_id,
                   pair.conn AS conn,
                   r
            """,
            pairs=[
                {
                    "src_unique_id": src,
                    "dst_unique_id": dst,
                    "conn": {
                        "status": conn.status,
                        "active": conn.active,
                        "batch_no": conn.batch_no,
                        "direction": conn.direction,
                    },
                }
                for src, dst, conn in connection_pairs
            ],
        )

        existing_pairs = {(record["src_unique_id"], record["dst_unique_id"]) for record in existing_connections}
        to_update = existing_connections
        to_create = [
            (src, dst, conn)
            for src, dst, conn in connection_pairs
            if (src, dst) not in existing_pairs and (dst, src) not in existing_pairs
        ]

        updated_count = 0
        created_count = 0

        if to_update:
            summary = await self.neo4j_manager.execute_write(
                """
                UNWIND $updates AS update
                MATCH (a:Node {unique_id: update.src_unique_id})-[r:CONNECTED_TO]-(b:Node {unique_id: update.dst_unique_id})
                SET r.status = update.status,
                    r.last_updated = $last_updated,
                    r.active = update.active,
                    r.batch_no = update.batch_no
                """,
                updates=[
                    {
                        "src_unique_id": record["src_unique_id"],
                        "dst_unique_id": record["dst_unique_id"],
                        "status": record["conn"]["status"],
                        "active": record["conn"]["active"],
                        "batch_no": record["conn"]["batch_no"],
                    }
                    for record in to_update
                ],
                last_updated=current_time,
            )
            updated_count = _counter_value(summary, "properties_set")

        if to_create:
            all_node_ids = list({src for src, dst, _ in to_create} | {dst for src, dst, _ in to_create})
            existing_nodes = await self.neo4j_manager.execute_read(
                """
                UNWIND $node_ids AS node_id
                MATCH (n:Node {unique_id: node_id})
                RETURN node_id
                """,
                node_ids=all_node_ids,
            )
            valid_node_ids = {record["node_id"] for record in existing_nodes}
            valid_to_create = [
                (src, dst, conn)
                for src, dst, conn in to_create
                if src in valid_node_ids and dst in valid_node_ids
            ]
            if valid_to_create:
                summary = await self.neo4j_manager.execute_write(
                    """
                    UNWIND $creates AS create
                    MATCH (src:Node {unique_id: create.src_unique_id})
                    MATCH (dst:Node {unique_id: create.dst_unique_id})
                    CREATE (src)-[r:CONNECTED_TO]->(dst)
                    SET r.status = create.status,
                        r.direction = create.direction,
                        r.last_updated = $last_updated,
                        r.active = create.active,
                        r.batch_no = create.batch_no
                    """,
                    creates=[
                        {
                            "src_unique_id": src,
                            "dst_unique_id": dst,
                            "status": conn.status,
                            "direction": conn.direction,
                            "active": conn.active,
                            "batch_no": conn.batch_no,
                        }
                        for src, dst, conn in valid_to_create
                    ],
                    last_updated=current_time,
                )
                created_count = _counter_value(summary, "relationships_created")

    async def delete_node_by_unique_id(self, unique_id: str) -> bool:
        relation_summary = await self.neo4j_manager.execute_write(
            """
            MATCH (n:Node {unique_id: $unique_id})-[r]-()
            DELETE r
            """,
            unique_id=unique_id,
        )
        summary = await self.neo4j_manager.execute_write(
            """
            MATCH (n:Node {unique_id: $unique_id})
            DELETE n
            """,
            unique_id=unique_id,
        )
        deleted = bool(summary and summary.counters.nodes_deleted > 0)
        logger.info(
            "node_topology: Neo4j 节点删除完成 unique_id=%s relationships_deleted=%s nodes_deleted=%s",
            unique_id,
            _counter_value(relation_summary, "relationships_deleted"),
            _counter_value(summary, "nodes_deleted"),
        )
        return deleted

    @staticmethod
    def _chunks(items, batch_size: int):
        for index in range(0, len(items), batch_size):
            yield items[index:index + batch_size]


class NodeTopologyDimNodeRepository:
    """封装 `node_topology` 任务的维表写入语义。"""

    def __init__(self, mysql_manager: "RelationalStorageManager") -> None:
        self.mysql_manager = mysql_manager

    async def update_node(
        self,
        node: "DimNodeRecord",
        update_current_link_count: bool = True,
    ) -> None:
        if not node.validate():
            logger.warning(
                "维表 record 校验失败，跳过更新 node_id=%s lat=%s lon=%s",
                node.node_id,
                node.lat,
                node.lon,
            )
            return

        params = {
            "node_id": node.node_id,
            "node_type": node.node_type,
            "callsign": node.callsign if node.callsign else None,
            "frequency": node.frequency if node.frequency else None,
            "tone": node.tone,
            "owner": node.owner if node.owner else None,
            "affiliation": node.affiliation if node.affiliation else None,
            "site_name": node.site_name if node.site_name else None,
            "features": ",".join(node.features) if node.features else None,
            "affiliation_type": node.affiliation_type if node.affiliation_type else None,
            "country": node.country if node.country else None,
            "continent": node.continent if node.continent else None,
            "is_active": 1 if node.active else 0,
            "last_seen": node.last_seen,
            "node_rank": node.node_rank if node.node_rank else None,
            "mobility_type": node.mobility_type if node.mobility_type else None,
            "first_seen_at": node.first_seen_at,
            "latitude": node.lat,
            "longitude": node.lon,
            "location_desc": node.location_desc if node.location_desc else None,
            "is_mobile": 1 if node.is_mobile else 0 if node.is_mobile is not None else None,
            "app_version": node.app_version if node.app_version else None,
            "is_bridge": 1 if node.is_bridge else 0 if node.is_bridge is not None else None,
            "access_webtransceiver": 1 if node.access_webtransceiver else 0,
            "ip_address": node.ip_address if node.ip_address else None,
            "timezone_offset": node.timezone_offset,
            "is_nnx": 1 if node.is_nnx else 0,
            "hardware_type": node.hardware_type if node.hardware_type else None,
            "total_keyups": node.total_keyups if node.total_keyups is not None else 0,
            "history_total_keyups": node.history_total_keyups if node.history_total_keyups is not None else 0,
            "total_tx_time": node.total_tx_time if node.total_tx_time is not None else 0,
            "history_tx_time": node.history_tx_time if node.history_tx_time is not None else 0,
            "access_telephoneportal": 1 if node.access_telephoneportal else 0,
            "access_functionlist": 1 if node.access_functionlist else 0,
            "access_reverseautopatch": 1 if node.access_reverseautopatch else 0,
            "seqno": node.seqno if node.seqno is not None else 0,
            "timeout": node.timeout if node.timeout is not None else 0,
            "totalexecdcommands": node.totalexecdcommands if node.totalexecdcommands is not None else 0,
            "apprptuptime": node.apprptuptime,
            "current_link_count": node.current_link_count,
        }
        set_clauses = [
            "node_type = :node_type",
            "callsign = :callsign",
            "frequency = :frequency",
            "tone = :tone",
            "owner = :owner",
            "affiliation = :affiliation",
            "site_name = :site_name",
            "features = :features",
            "affiliation_type = :affiliation_type",
            "country = :country",
            "continent = :continent",
            "is_active = :is_active",
            "last_seen = :last_seen",
            "node_rank = :node_rank",
            "mobility_type = :mobility_type",
            "first_seen_at = :first_seen_at",
            "latitude = :latitude",
            "longitude = :longitude",
            "location_desc = :location_desc",
            "is_mobile = :is_mobile",
            "app_version = :app_version",
            "is_bridge = :is_bridge",
            "access_webtransceiver = :access_webtransceiver",
            "ip_address = :ip_address",
            "timezone_offset = :timezone_offset",
            "is_nnx = :is_nnx",
            "hardware_type = :hardware_type",
            "total_keyups = :total_keyups",
            "history_total_keyups = :history_total_keyups",
            "total_tx_time = :total_tx_time",
            "history_tx_time = :history_tx_time",
            "access_telephoneportal = :access_telephoneportal",
            "access_functionlist = :access_functionlist",
            "access_reverseautopatch = :access_reverseautopatch",
            "seqno = :seqno",
            "timeout = :timeout",
            "totalexecdcommands = :totalexecdcommands",
            "last_info_sync_time = CURRENT_TIMESTAMP",
        ]
        if node.apprptuptime is not None:
            set_clauses.append("apprptuptime = :apprptuptime")
        if update_current_link_count:
            set_clauses.append("current_link_count = :current_link_count")

        await self.mysql_manager.execute_statement(
            f"""
            UPDATE dim_asl_node_detail SET
            {", ".join(set_clauses)}
            WHERE node_id = :node_id
            """,
            params,
        )
class NodeTopologyOdsRepository:
    """封装 `node_topology` 任务的 ODS 写入语义。"""

    def __init__(self, mysql_manager: "RelationalStorageManager") -> None:
        self.mysql_manager = mysql_manager

    async def insert_detail(self, detail: OdsNodeDetailRecord) -> None:
        if not detail.validate():
            logger.warning("ODS record 校验失败，跳过写入: %s", detail.node_id)
            return

        params = {
            "node_id": detail.node_id,
            "node_type": detail.node_type,
            "callsign": detail.callsign,
            "frequency": detail.frequency,
            "tone": detail.tone,
            "affiliation": detail.affiliation,
            "site_name": detail.site_name,
            "is_active": 1 if detail.is_active else 0 if detail.is_active is not None else None,
            "last_seen": detail.last_seen,
            "latitude": detail.latitude,
            "longitude": detail.longitude,
            "app_version": detail.app_version,
            "ip": detail.ip,
            "timezone_offset": detail.timezone_offset,
            "is_nnx": 1 if detail.is_nnx else 0 if detail.is_nnx is not None else None,
            "total_keyups": detail.total_keyups,
            "total_tx_time": detail.total_tx_time,
            "access_webtransceiver": 1 if detail.access_webtransceiver else 0 if detail.access_webtransceiver is not None else None,
            "access_telephoneportal": 1 if detail.access_telephoneportal else 0 if detail.access_telephoneportal is not None else None,
            "access_functionlist": 1 if detail.access_functionlist else 0 if detail.access_functionlist is not None else None,
            "access_reverseautopatch": 1 if detail.access_reverseautopatch else 0 if detail.access_reverseautopatch is not None else None,
            "seqno": detail.seqno,
            "timeout": detail.timeout,
            "apprptuptime": detail.apprptuptime,
            "total_execd_commands": detail.total_execd_commands,
            "max_uptime": detail.max_uptime,
            "current_link_count": detail.current_link_count,
            "linked_nodes": json.dumps(detail.linked_nodes) if detail.linked_nodes else None,
            "links": json.dumps(detail.links) if detail.links is not None else None,
            "port": detail.port,
            "batch_no": int(detail.batch_no) if detail.batch_no is not None else None,
            "connection_info": json.dumps(detail.connection_info, ensure_ascii=True) if detail.connection_info else None,
        }
        await self.mysql_manager.execute_statement(
            """
            INSERT INTO ods_asl_node_detail
            (node_id, node_type, callsign, frequency, tone, affiliation, site_name,
             is_active, last_seen, latitude, longitude, app_version, ip, timezone_offset,
             is_nnx, total_keyups, total_tx_time, access_webtransceiver,
             access_telephoneportal, access_functionlist, access_reverseautopatch,
             seqno, timeout, apprptuptime, total_execd_commands, max_uptime,
             current_link_count, linked_nodes, links, port, batch_no, connection_info)
            VALUES
            (:node_id, :node_type, :callsign, :frequency, :tone, :affiliation, :site_name,
             :is_active, :last_seen, :latitude, :longitude, :app_version, :ip, :timezone_offset,
             :is_nnx, :total_keyups, :total_tx_time, :access_webtransceiver,
             :access_telephoneportal, :access_functionlist, :access_reverseautopatch,
             :seqno, :timeout, :apprptuptime, :total_execd_commands, :max_uptime,
             :current_link_count, :linked_nodes, :links, :port, :batch_no, :connection_info)
            ON DUPLICATE KEY UPDATE
             node_type = VALUES(node_type),
             callsign = VALUES(callsign),
             frequency = VALUES(frequency),
             tone = VALUES(tone),
             affiliation = VALUES(affiliation),
             site_name = VALUES(site_name),
             is_active = VALUES(is_active),
             last_seen = VALUES(last_seen),
             latitude = VALUES(latitude),
             longitude = VALUES(longitude),
             app_version = VALUES(app_version),
             ip = VALUES(ip),
             timezone_offset = VALUES(timezone_offset),
             is_nnx = VALUES(is_nnx),
             total_keyups = VALUES(total_keyups),
             total_tx_time = VALUES(total_tx_time),
             access_webtransceiver = VALUES(access_webtransceiver),
             access_telephoneportal = VALUES(access_telephoneportal),
             access_functionlist = VALUES(access_functionlist),
             access_reverseautopatch = VALUES(access_reverseautopatch),
             seqno = VALUES(seqno),
             timeout = VALUES(timeout),
             apprptuptime = VALUES(apprptuptime),
             total_execd_commands = VALUES(total_execd_commands),
             max_uptime = VALUES(max_uptime),
             current_link_count = VALUES(current_link_count),
             linked_nodes = VALUES(linked_nodes),
             links = VALUES(links),
             port = VALUES(port),
             connection_info = VALUES(connection_info),
             update_time = CURRENT_TIMESTAMP
            """,
            params,
        )

    async def load_batch_details(self, batch_no: str) -> list[OdsNodeDetailRecord]:
        rows = await self.mysql_manager.execute_query(
            """
            SELECT node_id, node_type, callsign, frequency, tone, affiliation, site_name,
                   is_active, last_seen, latitude, longitude, app_version, ip, timezone_offset,
                   is_nnx, total_keyups, total_tx_time, access_webtransceiver,
                   access_telephoneportal, access_functionlist, access_reverseautopatch,
                   seqno, timeout, apprptuptime, total_execd_commands, max_uptime,
                   current_link_count, linked_nodes, links, port, batch_no, connection_info
            FROM ods_asl_node_detail
            WHERE batch_no = :batch_no
            """,
            {"batch_no": batch_no},
        ) or []
        return [self._row_to_detail(row) for row in rows]

    @staticmethod
    def _row_to_detail(row) -> OdsNodeDetailRecord:
        return OdsNodeDetailRecord(
            node_id=int(row["node_id"]),
            node_type=str(row.get("node_type") or "allstarlink").lower(),
            callsign=row.get("callsign"),
            frequency=row.get("frequency"),
            tone=row.get("tone"),
            affiliation=row.get("affiliation"),
            site_name=row.get("site_name"),
            is_active=bool(row.get("is_active")) if row.get("is_active") is not None else None,
            last_seen=row.get("last_seen"),
            latitude=row.get("latitude"),
            longitude=row.get("longitude"),
            app_version=row.get("app_version"),
            ip=row.get("ip"),
            timezone_offset=row.get("timezone_offset"),
            is_nnx=bool(row.get("is_nnx")) if row.get("is_nnx") is not None else None,
            total_keyups=row.get("total_keyups"),
            total_tx_time=row.get("total_tx_time"),
            access_webtransceiver=bool(row.get("access_webtransceiver")) if row.get("access_webtransceiver") is not None else None,
            access_telephoneportal=bool(row.get("access_telephoneportal")) if row.get("access_telephoneportal") is not None else None,
            access_functionlist=bool(row.get("access_functionlist")) if row.get("access_functionlist") is not None else None,
            access_reverseautopatch=bool(row.get("access_reverseautopatch")) if row.get("access_reverseautopatch") is not None else None,
            seqno=row.get("seqno"),
            timeout=row.get("timeout"),
            apprptuptime=row.get("apprptuptime"),
            total_execd_commands=row.get("total_execd_commands"),
            max_uptime=row.get("max_uptime"),
            current_link_count=row.get("current_link_count"),
            linked_nodes=NodeTopologyOdsRepository._load_json(row.get("linked_nodes"), []),
            links=NodeTopologyOdsRepository._load_json(row.get("links"), None),
            port=row.get("port"),
            batch_no=str(row.get("batch_no") or ""),
            connection_info=NodeTopologyOdsRepository._load_json(row.get("connection_info"), None),
        )

    @staticmethod
    def _load_json(value, default):
        if value in (None, ""):
            return default
        if isinstance(value, (dict, list)):
            return value
        try:
            return json.loads(value)
        except (TypeError, ValueError, json.JSONDecodeError):
            return default

@dataclass
class NodeTopologyRepositories:
    """聚合 `node_topology` 任务所需的全部 repository。"""

    graph: NodeTopologyGraphRepository
    dim_node: NodeTopologyDimNodeRepository
    ods: NodeTopologyOdsRepository

    async def upsert_primary_graph_node(self, bundle: CanonicalNodeBundle) -> None:
        await self.graph.upsert_node(GraphMapper.map_node(bundle.primary_node))

    async def upsert_linked_graph_nodes(self, bundle: CanonicalNodeBundle) -> None:
        for linked_node in bundle.linked_nodes:
            await self.graph.upsert_node(
                GraphMapper.map_node(linked_node),
                preserve_uptime=True,
            )

    async def upsert_topology(self, bundle: CanonicalNodeBundle) -> None:
        connection_records = GraphMapper.map_connections(bundle.connections)
        if connection_records:
            await self.graph.upsert_topology(bundle.primary_node.node_id, connection_records)

    async def refresh_linked_graph_nodes(self, bundle: CanonicalNodeBundle) -> None:
        for linked_node in bundle.linked_nodes:
            await self.graph.upsert_node(
                GraphMapper.map_node(linked_node),
                preserve_counters=True,
                preserve_uptime=True,
            )

    async def upsert_dim_nodes(self, bundle: CanonicalNodeBundle) -> None:
        await self.dim_node.update_node(DimNodeMapper.map_node(bundle.primary_node))
        for linked_node in bundle.linked_nodes:
            await self.dim_node.update_node(
                DimNodeMapper.map_node(linked_node),
                update_current_link_count=False,
            )

    async def write_ods_snapshot(self, bundle: CanonicalNodeBundle) -> None:
        await self.ods.insert_detail(OdsMapper.map_bundle(bundle))

    async def delete_offline_node(self, node_id: str, batch_no: str | None) -> bool:
        return await self.graph.delete_node_by_unique_id(f"{node_id}_{batch_no}")
