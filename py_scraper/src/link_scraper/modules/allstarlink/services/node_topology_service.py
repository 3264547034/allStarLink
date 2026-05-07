"""`node_topology` 任务的运行时装配。"""

from dataclasses import dataclass

from ....app.context import AppContext
from ....sources import SourceComponents, build_source_components
from ....utils import GeoEnricher
from ..repositories.node_topology_repository import (
    NodeTopologyGraphRepository,
    NodeTopologyRepositories,
)
from ..repositories.node_list_snapshot_repository import NodeListSnapshotRepository
from .node_topology_fetch_service import NodeTopologyFetchService
from .node_topology_graph_sync_service import NodeTopologyGraphSyncService
from .node_topology_parse_service import NodeTopologyParseService
from .node_topology_worker import NodeTopologyRequestCoordinator, NodeTopologyWorker

class NodeTopologySyncService:
    """负责把节点详情同步到图和维表。"""

    def __init__(self, repositories: NodeTopologyRepositories) -> None:
        self.repositories = repositories

    async def sync_bundle(self, bundle) -> None:
        await self.repositories.upsert_dim_nodes(bundle)


class NodeTopologyOdsService:
    """负责把节点详情追加写入 ODS 明细。"""

    def __init__(self, repositories: NodeTopologyRepositories) -> None:
        self.repositories = repositories

    async def write_bundle(self, bundle) -> None:
        await self.repositories.write_ods_snapshot(bundle)


@dataclass
class NodeTopologyRuntime:
    """`node_topology` 任务运行所需依赖集合。"""

    source_components: SourceComponents
    repositories: NodeTopologyRepositories
    workers: list[NodeTopologyWorker]

    async def close(self) -> None:
        await self.source_components.client.close()


def build_node_topology_runtime(context: AppContext) -> NodeTopologyRuntime:
    """装配 `node_topology` 任务运行时依赖。"""

    source_components = build_source_components("allstarlink", context.settings)
    repositories = NodeTopologyRepositories.build(
        graph_manager=context.graph_storage_manager,
        mysql_manager=context.relational_storage_manager,
    )

    # 1. 创建地理增强器
    geo_enricher = GeoEnricher(context.redis_client)

    fetch_service = NodeTopologyFetchService(source_components.client)
    # 2. 注入地理增强器到解析服务
    parse_service = NodeTopologyParseService(source_components.mapper, geo_enricher)
    sync_service = NodeTopologySyncService(repositories)
    ods_service = NodeTopologyOdsService(repositories)
    snapshot_repository = NodeListSnapshotRepository(
        context.redis_client,
        context.relational_storage_manager,
    )
    graph_sync_service = None
    if context.settings.enable_graph_sync:
        graph_sync_service = NodeTopologyGraphSyncService(
            repositories,
            snapshot_repository,
            context.redis_client,
            context.relational_storage_manager,
        )

    # 1. 使用共享请求协调器统一控制请求启动节奏和并发数。
    # 2. 所有 worker 共享同一个 Redis 队列与同一个全局限流器。
    # 3. 固定为 3 个请求并发槽位，请求启动时刻按 0.3-0.5 秒错峰。
    request_coordinator = NodeTopologyRequestCoordinator(
        rate_limiter=context.allstarlink_rate_limiter,
        network_config=context.settings.allstarlink.network,
        max_inflight_requests=3,
    )
    workers = [
        NodeTopologyWorker(
            redis_queue=context.priority_queue,
            network_config=context.settings.allstarlink.network,
            rate_limiter=context.allstarlink_rate_limiter,
            fetch_service=fetch_service,
            parse_service=parse_service,
            sync_service=sync_service,
            ods_service=ods_service,
            repositories=repositories,
            snapshot_repository=snapshot_repository,
            graph_sync_service=graph_sync_service,
            worker_name=f"worker-{index + 1}",
            request_coordinator=request_coordinator,
            batch_manager=context.batch_manager,
        )
        for index in range(3)
    ]

    return NodeTopologyRuntime(
        source_components=source_components,
        repositories=repositories,
        workers=workers,
    )
