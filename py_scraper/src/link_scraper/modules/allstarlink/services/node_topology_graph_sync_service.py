"""AllStarLink batch Neo4j rebuild service."""

from __future__ import annotations

from datetime import datetime
import logging
from typing import Any

from ..models.domain import NodeOnlineListItem
from ..models.record import GraphConnectionRecord, GraphNodeRecord, OdsNodeDetailRecord
from ..repositories import NodeListSnapshotRepository
from ..repositories.node_topology_repository import NodeTopologyRepositories
from ....utils.neo4j_topology_task_repository import Neo4jTopologyTaskRepository
from ....utils.neo4j_topology_write_lock import Neo4jTopologyWriteLock

logger = logging.getLogger(__name__)


class NodeTopologyGraphSyncService:
    """Rebuild AllStarLink topology for a completed batch from ODS details."""

    def __init__(
        self,
        repositories: NodeTopologyRepositories,
        node_list_repository: NodeListSnapshotRepository,
        redis_client,
        mysql_manager,
    ) -> None:
        self.repositories = repositories
        self.node_list_repository = node_list_repository
        self.redis_client = redis_client
        self.topology_task_repository = Neo4jTopologyTaskRepository(mysql_manager)
        self.write_lock = Neo4jTopologyWriteLock(redis_client)

    async def sync_batch(self, batch_no: str) -> None:
        lock_token = await self.write_lock.acquire(f"{batch_no}:allstarlink:node_topology")
        try:
            details = await self.repositories.ods.load_batch_details(batch_no)
            graph_nodes, graph_relations, online_stubs = self._build_graph_data(details, batch_no)
            await self.repositories.graph.upsert_nodes(graph_nodes)
            await self.node_list_repository.upsert_online_list_stubs(online_stubs)
            await self.repositories.graph.upsert_topology_batch(graph_relations)
            logger.info(
                "allstarlink graph sync finished, batch_no=%s, details=%s, nodes=%s, relations=%s",
                batch_no,
                len(details),
                len(graph_nodes),
                len(graph_relations),
            )
            await self.topology_task_repository.mark_success(batch_no, "allstarlink", "node_topology")
        except Exception as exc:
            await self.topology_task_repository.mark_failed(
                batch_no,
                "allstarlink",
                "node_topology",
                f"{type(exc).__name__}: {exc}",
            )
            logger.error("allstarlink graph sync failed, batch_no=%s, error=%s", batch_no, exc, exc_info=True)
        finally:
            await self.write_lock.release(lock_token)

    def _build_graph_data(
        self,
        details: list[OdsNodeDetailRecord],
        batch_no: str,
    ) -> tuple[list[GraphNodeRecord], list[GraphConnectionRecord], list[NodeOnlineListItem]]:
        nodes_by_id: dict[str, GraphNodeRecord] = {}
        details_by_id = {str(detail.node_id): detail for detail in details}
        linked_raw_by_id: dict[str, dict[str, Any]] = {}

        for detail in details:
            nodes_by_id[str(detail.node_id)] = self._detail_to_graph_node(detail, batch_no)
            for item in detail.linked_nodes or []:
                target_id = str(item.get("name") or "")
                if target_id:
                    linked_raw_by_id[target_id] = item

        for node_id, raw in linked_raw_by_id.items():
            if node_id in nodes_by_id:
                continue
            detail = details_by_id.get(node_id)
            nodes_by_id[node_id] = (
                self._detail_to_graph_node(detail, batch_no)
                if detail else self._linked_stub_to_graph_node(raw, batch_no)
            )

        relations_by_key: dict[tuple[str, str], GraphConnectionRecord] = {}
        for detail in details:
            connection_info = detail.connection_info or {}
            for item in connection_info.get("relations", []):
                source_id = str(item.get("source_id") or "")
                target_id = str(item.get("target_id") or "")
                if not source_id or not target_id:
                    continue
                key = tuple(sorted((source_id, target_id)))
                relations_by_key[key] = GraphConnectionRecord(
                    src_unique_id=f"{source_id}_{batch_no}",
                    dst_unique_id=f"{target_id}_{batch_no}",
                    source_id=source_id,
                    target_id=target_id,
                    status=self._relation_status(detail, target_id),
                    direction=str(item.get("direction") or ""),
                    last_updated=datetime.now(),
                    active=True,
                    batch_no=batch_no,
                )

        online_stubs = [
            self._linked_stub_to_online_item(raw, batch_no)
            for node_id, raw in linked_raw_by_id.items()
            if node_id not in details_by_id and self._is_allstarlink_linked_node(raw)
        ]
        return list(nodes_by_id.values()), list(relations_by_key.values()), online_stubs

    @staticmethod
    def _detail_to_graph_node(detail: OdsNodeDetailRecord, batch_no: str) -> GraphNodeRecord:
        return GraphNodeRecord(
            unique_id=f"{detail.node_id}_{batch_no}",
            node_id=str(detail.node_id),
            callsign=detail.callsign or "",
            node_type=NodeTopologyGraphSyncService._normalize_node_type(detail.node_type, "allstarlink"),
            lat=float(detail.latitude or 0.0),
            lon=float(detail.longitude or 0.0),
            apprptuptime=detail.apprptuptime,
            total_keyups=detail.total_keyups,
            total_tx_time=detail.total_tx_time,
            last_seen=detail.last_seen.isoformat() if hasattr(detail.last_seen, "isoformat") else None,
            active=True if detail.is_active is None else bool(detail.is_active),
            updated_at=datetime.now().isoformat(),
            node_rank="unknown",
            features=[],
            tone=NodeTopologyGraphSyncService._float_or_none(detail.tone),
            location_desc=None,
            hardware_type="unknown",
            site_name=detail.site_name,
            connections=detail.current_link_count,
            batch_no=batch_no,
        )

    @staticmethod
    def _linked_stub_to_graph_node(raw: dict[str, Any], batch_no: str) -> GraphNodeRecord:
        node_id = str(raw.get("name") or "")
        server = raw.get("server", {}) if isinstance(raw.get("server"), dict) else {}
        return GraphNodeRecord(
            unique_id=f"{node_id}_{batch_no}",
            node_id=node_id,
            callsign=str(raw.get("callsign") or ""),
            node_type="allstarlink" if NodeTopologyGraphSyncService._is_allstarlink_linked_node(raw) else "others",
            lat=NodeTopologyGraphSyncService._float_or_default(server.get("Latitude"), 0.0),
            lon=NodeTopologyGraphSyncService._float_or_default(server.get("Logitude"), 0.0),
            apprptuptime=None,
            total_keyups=None,
            total_tx_time=None,
            last_seen=None,
            active=True,
            updated_at=datetime.now().isoformat(),
            node_rank="unknown",
            features=[],
            tone=NodeTopologyGraphSyncService._float_or_none(raw.get("node_tone")),
            location_desc=None,
            hardware_type="unknown",
            site_name=server.get("SiteName"),
            connections=None,
            batch_no=batch_no,
        )

    @staticmethod
    def _linked_stub_to_online_item(raw: dict[str, Any], batch_no: str) -> NodeOnlineListItem:
        server = raw.get("server", {}) if isinstance(raw.get("server"), dict) else {}
        return NodeOnlineListItem(
            node_id=int(raw.get("name")),
            batch_no=batch_no,
            callsign=str(raw.get("callsign") or ""),
            frequency=str(raw.get("node_frequency") or ""),
            tone=str(raw.get("node_tone") or ""),
            location=str(server.get("Location") or ""),
            country="",
            site_name=str(server.get("SiteName") or ""),
            affiliation=str(server.get("Affiliation") or ""),
            connections=0,
            latitude=NodeTopologyGraphSyncService._float_or_none(server.get("Latitude")),
            longitude=NodeTopologyGraphSyncService._float_or_none(server.get("Logitude")),
        )

    @staticmethod
    def _relation_status(detail: OdsNodeDetailRecord, target_id: str) -> str:
        for item in detail.linked_nodes or []:
            if str(item.get("name") or "") == target_id:
                return str(item.get("Status") or "Inactive")
        return "Inactive"

    @staticmethod
    def _is_allstarlink_linked_node(raw: dict[str, Any]) -> bool:
        return "Node_ID" in raw

    @staticmethod
    def _normalize_node_type(value, default: str) -> str:
        return str(value or default).lower()

    @staticmethod
    def _float_or_default(value, default: float) -> float:
        try:
            return float(value)
        except (TypeError, ValueError):
            return default

    @staticmethod
    def _float_or_none(value):
        try:
            if value in (None, ""):
                return None
            return float(value)
        except (TypeError, ValueError):
            return None
