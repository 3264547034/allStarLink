"""Configuration management."""

import os
from dataclasses import dataclass


@dataclass
class Neo4jConfig:
    uri: str
    user: str
    password: str


@dataclass
class RedisConfig:
    host: str
    port: int
    password: str
    db: int


@dataclass
class MySQLConfig:
    host: str
    user: str
    password: str
    database: str
    charset: str


@dataclass
class ClickHouseConfig:
    host: str
    port: int
    user: str
    password: str
    database: str


@dataclass
class NetworkRuntimeConfig:
    """跨 source 共享的网络访问控制参数。"""

    rate_limit: int
    rate_limit_window: int
    max_retries: int
    retry_backoff: int
    cooldown_429: int
    request_delay_min: float
    request_delay_max: float
    request_timeout_seconds: float
    proxy_url: str | None = None
    proxy_enabled: bool = True


@dataclass
class AllStarLinkSourceConfig:
    """AllStarLink 数据源接口配置。"""

    node_details_url: str
    node_online_list_url: str
    asl_node_online_map_url: str
    asl_online_count_url: str


@dataclass
class ArednSourceConfig:
    """AREDN 数据源接口配置。"""

    online_json_url: str
    request_timeout_seconds: float


@dataclass
class BrandmeisterSourceConfig:
    """BrandMeister 数据源接口配置。"""

    realtime_url: str
    api_base_url: str
    request_timeout_seconds: float
    talkgroup_batch_size: int


@dataclass
class PriorityConfig:
    high: int
    normal: int
    low: int


@dataclass
class TaskScheduleConfig:
    """单个任务的启停与调度参数。"""

    enabled: bool
    mode: str
    interval_seconds: int | None = None
    timeout_seconds: float | None = None
    cooldown_seconds: float = 5.0
    max_consecutive_failures: int = 3


@dataclass
class NodeDetailBackfillTaskConfig:
    """ASL 节点详情补全任务配置。"""

    enabled: bool
    mode: str
    consume_interval_seconds: int = 5
    stale_after_hours: int = 24
    reschedule_after_hours: int = 24
    timeout_seconds: float | None = None
    cooldown_seconds: float = 30.0
    max_consecutive_failures: int = 3


@dataclass
class AllStarLinkTasksConfig:
    """AllStarLink 下各任务的配置集合。"""

    node_topology: TaskScheduleConfig
    node_list_snapshot: TaskScheduleConfig
    node_online_count: TaskScheduleConfig
    node_detail_backfill: NodeDetailBackfillTaskConfig


@dataclass
class ArednTasksConfig:
    """AREDN 下各任务的配置集合。"""

    online_snapshot: TaskScheduleConfig


@dataclass
class BrandmeisterTasksConfig:
    """BrandMeister 下各任务的配置集合。"""

    device_master: TaskScheduleConfig
    cluster: TaskScheduleConfig
    talkgroup: TaskScheduleConfig


@dataclass
class SourceRuntimeConfig:
    """source 级运行配置。"""

    enabled: bool
    max_parallel_jobs: int


@dataclass
class AllStarLinkRuntimeConfig(SourceRuntimeConfig):
    """AllStarLink 模块配置。"""

    source: AllStarLinkSourceConfig
    network: NetworkRuntimeConfig
    tasks: AllStarLinkTasksConfig


@dataclass
class ArednRuntimeConfig(SourceRuntimeConfig):
    """AREDN 模块配置。"""

    source: ArednSourceConfig
    tasks: ArednTasksConfig


@dataclass
class BrandmeisterRuntimeConfig(SourceRuntimeConfig):
    """BrandMeister 模块配置。"""

    source: BrandmeisterSourceConfig
    tasks: BrandmeisterTasksConfig


@dataclass
class SchedulerConfig:
    """统一调度器配置。"""

    shutdown_timeout_seconds: int
    max_total_jobs: int


@dataclass
class Settings:
    neo4j: Neo4jConfig
    clickhouse: ClickHouseConfig
    redis: RedisConfig
    mysql: MySQLConfig
    network: NetworkRuntimeConfig
    priority: PriorityConfig
    scheduler: SchedulerConfig
    allstarlink: AllStarLinkRuntimeConfig
    aredn: ArednRuntimeConfig
    brandmeister: BrandmeisterRuntimeConfig
    source_name: str
    enabled_modules: tuple[str, ...]
    enable_graph_sync: bool

    @classmethod
    def load(cls) -> "Settings":
        """统一加载运行配置。"""

        source_name = os.getenv("SOURCE_NAME", "allstarlink").strip().lower() or "allstarlink"
        enabled_modules = _read_enabled_modules_env(
            os.getenv("ENABLED_MODULES"),
            fallback_modules=("allstarlink", "aredn", "brandmeister"),
            fallback_source_name=source_name,
        )

        return cls(
            neo4j=Neo4jConfig(
                uri=os.getenv("NEO4J_URI", "bolt://120.55.68.52.180:7687"),
                user=os.getenv("NEO4J_USER", "neo4j"),
                password=os.getenv("NEO4J_PASSWORD", "0595"),
            ),
            redis=RedisConfig(
                host=os.getenv("REDIS_HOST", "120.55.68.52.180"),
                port=int(os.getenv("REDIS_PORT", "6379")),
                password=os.getenv("REDIS_PASSWORD", "0595"),
                db=int(os.getenv("REDIS_DB", "0")),
            ),
            mysql=MySQLConfig(
                host=os.getenv("MYSQL_HOST", "120.55.68.52"),
                user=os.getenv("MYSQL_USER", "root"),
                password=os.getenv("MYSQL_PASSWORD", "0595"),
                database=os.getenv("MYSQL_DATABASE", "allStarLink"),
                charset=os.getenv("MYSQL_CHARSET", "utf8mb4"),
            ),
            clickhouse=ClickHouseConfig(
                host=os.getenv("CLICKHOUSE_HOST", "120.55.68.52"),
                port=int(os.getenv("CLICKHOUSE_PORT", "8123")),
                user=os.getenv("CLICKHOUSE_USER", "default"),
                password=os.getenv("CLICKHOUSE_PASSWORD", "0595"),
                database=os.getenv("CLICKHOUSE_DATABASE", "allstarlink"),
            ),
            network=NetworkRuntimeConfig(
                rate_limit=int(os.getenv("RATE_LIMIT", "60")),
                rate_limit_window=int(os.getenv("RATE_LIMIT_WINDOW", "60")),
                max_retries=int(os.getenv("MAX_RETRIES", "3")),
                retry_backoff=int(os.getenv("RETRY_BACKOFF", "2")),
                cooldown_429=int(os.getenv("COOLDOWN_429", "60")),
                request_delay_min=float(os.getenv("REQUEST_DELAY_MIN", "0.8")),
                request_delay_max=float(os.getenv("REQUEST_DELAY_MAX", "1.0")),
                request_timeout_seconds=float(os.getenv("REQUEST_TIMEOUT_SECONDS", "60")),
                proxy_url=os.getenv("SCRAPER_PROXY_URL", "http://120.55.68.52.180:7890"),
                proxy_enabled=_read_bool_env("SCRAPER_PROXY_ENABLED", False),
            ),
            priority=PriorityConfig(
                high=100,
                normal=50,
                low=10,
            ),
            scheduler=SchedulerConfig(
                shutdown_timeout_seconds=int(os.getenv("SCHEDULER_SHUTDOWN_TIMEOUT_SECONDS", "30")),
                max_total_jobs=int(os.getenv("SCHEDULER_MAX_TOTAL_JOBS", "10")),
            ),
            allstarlink=AllStarLinkRuntimeConfig(
                enabled=_read_bool_env("ALLSTARLINK_ENABLED", True),
                max_parallel_jobs=int(os.getenv("ALLSTARLINK_MAX_PARALLEL_JOBS", "2")),
                source=AllStarLinkSourceConfig(
                    node_details_url="https://stats.allstarlink.org/api/stats",
                    node_online_list_url="http://stats.allstarlink.org/api/stats/nodeList",
                    asl_node_online_map_url="https://stats.allstarlink.org/api/stats/mapData",
                    asl_online_count_url="https://www.allstarlink.org/starwars.php?total=1&1773825672828",
                ),
                network=NetworkRuntimeConfig(
                    rate_limit=int(os.getenv("ALLSTARLINK_RATE_LIMIT", "20")),
                    rate_limit_window=int(os.getenv("ALLSTARLINK_RATE_LIMIT_WINDOW", "60")),
                    max_retries=int(os.getenv("ALLSTARLINK_MAX_RETRIES", os.getenv("MAX_RETRIES", "3"))),
                    retry_backoff=int(
                        os.getenv("ALLSTARLINK_RETRY_BACKOFF", os.getenv("RETRY_BACKOFF", "2"))
                    ),
                    cooldown_429=int(
                        os.getenv("ALLSTARLINK_COOLDOWN_429", os.getenv("COOLDOWN_429", "30"))
                    ),
                    request_delay_min=float(os.getenv("ALLSTARLINK_REQUEST_DELAY_MIN", "3.0")),
                    request_delay_max=float(os.getenv("ALLSTARLINK_REQUEST_DELAY_MAX", "3.5")),
                    request_timeout_seconds=float(
                        os.getenv(
                            "ALLSTARLINK_REQUEST_TIMEOUT_SECONDS",
                            os.getenv("REQUEST_TIMEOUT_SECONDS", "60"),
                        )
                    ),
                    proxy_url=os.getenv(
                        "ALLSTARLINK_PROXY_URL",
                        os.getenv("SCRAPER_PROXY_URL", "http://120.55.68.52.180:7890"),
                    ),
                    proxy_enabled=_read_bool_env(
                        "ALLSTARLINK_PROXY_ENABLED",
                        _read_bool_env("SCRAPER_PROXY_ENABLED", False),
                    ),
                ),
                tasks=AllStarLinkTasksConfig(
                    node_topology=TaskScheduleConfig(
                        enabled=_read_bool_env("ALLSTARLINK_NODE_TOPOLOGY_ENABLED", True),
                        mode=os.getenv("ALLSTARLINK_NODE_TOPOLOGY_MODE", "continuous").strip().lower()
                        or "continuous",
                        interval_seconds=None,
                        timeout_seconds=float(
                            os.getenv("ALLSTARLINK_NODE_TOPOLOGY_TIMEOUT_SECONDS", "0")
                        )
                        or None,
                        cooldown_seconds=float(
                            os.getenv("ALLSTARLINK_NODE_TOPOLOGY_COOLDOWN_SECONDS", "5")
                        ),
                        max_consecutive_failures=int(
                            os.getenv("ALLSTARLINK_NODE_TOPOLOGY_MAX_CONSECUTIVE_FAILURES", "3")
                        ),
                    ),
                    node_list_snapshot=TaskScheduleConfig(
                        enabled=_read_bool_env("ALLSTARLINK_NODE_LIST_SNAPSHOT_ENABLED", True),
                        mode=os.getenv("ALLSTARLINK_NODE_LIST_SNAPSHOT_MODE", "continuous").strip().lower()
                        or "continuous",
                        interval_seconds=None,
                        timeout_seconds=float(
                            os.getenv("ALLSTARLINK_NODE_LIST_SNAPSHOT_TIMEOUT_SECONDS", "0")
                        )
                        or None,
                        cooldown_seconds=float(
                            os.getenv("ALLSTARLINK_NODE_LIST_SNAPSHOT_COOLDOWN_SECONDS", "5")
                        ),
                        max_consecutive_failures=int(
                            os.getenv("ALLSTARLINK_NODE_LIST_SNAPSHOT_MAX_CONSECUTIVE_FAILURES", "3")
                        ),
                    ),
                    node_online_count=TaskScheduleConfig(
                        enabled=_read_bool_env("ALLSTARLINK_NODE_ONLINE_COUNT_ENABLED", True),
                        mode=os.getenv("ALLSTARLINK_NODE_ONLINE_COUNT_MODE", "continuous").strip().lower()
                        or "continuous",
                        interval_seconds=None,
                        timeout_seconds=float(
                            os.getenv("ALLSTARLINK_NODE_ONLINE_COUNT_TIMEOUT_SECONDS", "0")
                        )
                        or None,
                        cooldown_seconds=float(
                            os.getenv("ALLSTARLINK_NODE_ONLINE_COUNT_COOLDOWN_SECONDS", "5")
                        ),
                        max_consecutive_failures=int(
                            os.getenv("ALLSTARLINK_NODE_ONLINE_COUNT_MAX_CONSECUTIVE_FAILURES", "3")
                        ),
                    ),
                    node_detail_backfill=NodeDetailBackfillTaskConfig(
                        enabled=_read_bool_env("ALLSTARLINK_NODE_DETAIL_BACKFILL_ENABLED", True),
                        mode=os.getenv(
                            "ALLSTARLINK_NODE_DETAIL_BACKFILL_MODE",
                            "continuous",
                        ).strip().lower()
                        or "continuous",
                        consume_interval_seconds=int(
                            os.getenv("ALLSTARLINK_NODE_DETAIL_BACKFILL_CONSUME_INTERVAL_SECONDS", "5")
                        ),
                        stale_after_hours=int(
                            os.getenv("ALLSTARLINK_NODE_DETAIL_BACKFILL_STALE_AFTER_HOURS", "24")
                        ),
                        reschedule_after_hours=int(
                            os.getenv("ALLSTARLINK_NODE_DETAIL_BACKFILL_RESCHEDULE_AFTER_HOURS", "24")
                        ),
                        timeout_seconds=float(
                            os.getenv("ALLSTARLINK_NODE_DETAIL_BACKFILL_TIMEOUT_SECONDS", "0")
                        )
                        or None,
                        cooldown_seconds=float(
                            os.getenv("ALLSTARLINK_NODE_DETAIL_BACKFILL_COOLDOWN_SECONDS", "30")
                        ),
                        max_consecutive_failures=int(
                            os.getenv(
                                "ALLSTARLINK_NODE_DETAIL_BACKFILL_MAX_CONSECUTIVE_FAILURES",
                                "3",
                            )
                        ),
                    ),
                ),
            ),
            aredn=ArednRuntimeConfig(
                enabled=_read_bool_env("AREDN_ENABLED", True),
                max_parallel_jobs=int(os.getenv("AREDN_MAX_PARALLEL_JOBS", "1")),
                source=ArednSourceConfig(
                    online_json_url="https://worldmap.arednmesh.org/data/out.json",
                    request_timeout_seconds=float(
                        os.getenv("AREDN_REQUEST_TIMEOUT_SECONDS", "600")
                    ),
                ),
                tasks=ArednTasksConfig(
                    online_snapshot=TaskScheduleConfig(
                        enabled=_read_bool_env("AREDN_ONLINE_SNAPSHOT_ENABLED", True),
                        mode=os.getenv("AREDN_ONLINE_SNAPSHOT_MODE", "continuous").strip().lower()
                        or "continuous",
                        interval_seconds=int(
                            os.getenv("AREDN_ONLINE_SNAPSHOT_INTERVAL_SECONDS", "3600")
                        ),
                        timeout_seconds=float(
                            os.getenv("AREDN_ONLINE_SNAPSHOT_TIMEOUT_SECONDS", "0")
                        )
                        or None,
                        cooldown_seconds=float(
                            os.getenv("AREDN_ONLINE_SNAPSHOT_COOLDOWN_SECONDS", "5")
                        ),
                        max_consecutive_failures=int(
                            os.getenv("AREDN_ONLINE_SNAPSHOT_MAX_CONSECUTIVE_FAILURES", "3")
                        ),
                    ),
                ),
            ),
            brandmeister=BrandmeisterRuntimeConfig(
                enabled=_read_bool_env("BRANDMEISTER_ENABLED", True),
                max_parallel_jobs=int(os.getenv("BRANDMEISTER_MAX_PARALLEL_JOBS", "3")),
                source=BrandmeisterSourceConfig(
                    realtime_url="https://api.brandmeister.network/infoService/",
                    api_base_url="https://api.brandmeister.network/v2/",
                    request_timeout_seconds=float(
                        os.getenv("BRANDMEISTER_REQUEST_TIMEOUT_SECONDS", "300")
                    ),
                    talkgroup_batch_size=int(
                        os.getenv("BRANDMEISTER_TALKGROUP_BATCH_SIZE", "20")
                    ),
                ),
                tasks=BrandmeisterTasksConfig(
                    device_master=TaskScheduleConfig(
                        enabled=_read_bool_env("BRANDMEISTER_DEVICE_MASTER_ENABLED", True),
                        mode=os.getenv("BRANDMEISTER_DEVICE_MASTER_MODE", "continuous").strip().lower()
                        or "continuous",
                        interval_seconds=int(
                            os.getenv("BRANDMEISTER_DEVICE_MASTER_INTERVAL_SECONDS", "3600")
                        ),
                        timeout_seconds=float(
                            os.getenv("BRANDMEISTER_DEVICE_MASTER_TIMEOUT_SECONDS", "0")
                        )
                        or None,
                        cooldown_seconds=float(
                            os.getenv("BRANDMEISTER_DEVICE_MASTER_COOLDOWN_SECONDS", "5")
                        ),
                        max_consecutive_failures=int(
                            os.getenv(
                                "BRANDMEISTER_DEVICE_MASTER_MAX_CONSECUTIVE_FAILURES",
                                "3",
                            )
                        ),
                    ),
                    cluster=TaskScheduleConfig(
                        enabled=_read_bool_env("BRANDMEISTER_CLUSTER_ENABLED", True),
                        mode=os.getenv("BRANDMEISTER_CLUSTER_MODE", "continuous").strip().lower()
                        or "continuous",
                        interval_seconds=int(
                            os.getenv("BRANDMEISTER_CLUSTER_INTERVAL_SECONDS", "3600")
                        ),
                        timeout_seconds=float(
                            os.getenv("BRANDMEISTER_CLUSTER_TIMEOUT_SECONDS", "0")
                        )
                        or None,
                        cooldown_seconds=float(
                            os.getenv("BRANDMEISTER_CLUSTER_COOLDOWN_SECONDS", "5")
                        ),
                        max_consecutive_failures=int(
                            os.getenv("BRANDMEISTER_CLUSTER_MAX_CONSECUTIVE_FAILURES", "3")
                        ),
                    ),
                    talkgroup=TaskScheduleConfig(
                        enabled=_read_bool_env("BRANDMEISTER_TALKGROUP_ENABLED", True),
                        mode=os.getenv("BRANDMEISTER_TALKGROUP_MODE", "continuous").strip().lower()
                        or "continuous",
                        interval_seconds=int(
                            os.getenv("BRANDMEISTER_TALKGROUP_INTERVAL_SECONDS", "3600")
                        ),
                        timeout_seconds=float(
                            os.getenv("BRANDMEISTER_TALKGROUP_TIMEOUT_SECONDS", "0")
                        )
                        or None,
                        cooldown_seconds=float(
                            os.getenv("BRANDMEISTER_TALKGROUP_COOLDOWN_SECONDS", "5")
                        ),
                        max_consecutive_failures=int(
                            os.getenv("BRANDMEISTER_TALKGROUP_MAX_CONSECUTIVE_FAILURES", "3")
                        ),
                    ),
                ),
            ),
            source_name=source_name,
            enabled_modules=enabled_modules,
            enable_graph_sync=_read_bool_env("ENABLE_GRAPH_SYNC", False),
        )


def _read_bool_env(name: str, default: bool) -> bool:
    """把常见的环境变量开关值统一解析为 bool。"""

    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _read_enabled_modules_env(
    value: str | None,
    fallback_modules: tuple[str, ...],
    fallback_source_name: str,
) -> tuple[str, ...]:
    if not value:
        modules = tuple(
            normalized
            for normalized in (item.strip().lower() for item in fallback_modules)
            if normalized
        )
        return modules or (fallback_source_name,)

    modules: list[str] = []
    for item in value.split(","):
        normalized = item.strip().lower()
        if normalized and normalized not in modules:
            modules.append(normalized)

    return tuple(modules or [fallback_source_name])
