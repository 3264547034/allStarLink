# CLAUDE.md

本文件用于说明 `py_scraper` 当前源码结构、模块职责、运行方式与开发约定。

如果文档与 `src/link_scraper/` 实际实现冲突，以源码为准。

## 项目概述

`py_scraper` 是一个基于 Python 的链路数据采集项目，当前采用 V3 模块化运行时架构，统一调度多个数据源模块，将采集结果写入：

1. MySQL
2. Neo4j
3. Redis

当前已接入的 source module：

1. `allstarlink`
2. `aredn`
3. `brandmeister`

项目目标：

1. 周期性抓取公网节点和链路数据
2. 保留 ODS 原始快照
3. 维护 DIM 最新态
4. 在 Neo4j 中保存节点和关系图
5. 用 Redis 管理批次、队列、运行锁和任务状态

## 当前源码目录

```text
src/link_scraper/
├── app/                     # 启动、容器、上下文、任务注册、调度器
├── config/                  # 全局配置与环境变量加载
├── database/                # MySQL / Neo4j 基础连接管理
├── modules/
│   ├── allstarlink/         # AllStarLink 模块
│   ├── aredn/               # AREDN 模块
│   └── brandmeister/        # BrandMeister 模块
├── sources/                 # source 组件工厂
├── task_queue/              # Redis 优先级队列
└── utils/                   # BatchManager、GeoEnricher、RateLimiter、Logger
```

各层职责：

1. `app/` 只负责应用编排，不承载数据源特有逻辑
2. `config/` 统一加载环境变量和运行时配置
3. `database/` 负责基础存储连接与执行
4. `modules/` 负责各数据源的 jobs / services / repositories / source / models
5. `task_queue/` 提供 Redis 优先级队列能力
6. `utils/` 提供跨模块共享的批次、限流、日志、地理增强等能力

## 核心架构原则

1. 生产实现只看 `src/link_scraper/`
2. 每个数据源模块自包含 `jobs / schedules / services / repositories / source / models`
3. 全局层只负责通用运行时能力，不承载 source 特有逻辑
4. 优先保留 ODS 原始数据，再抽取 DIM 当前态
5. 当值未知时写 `NULL`，不要伪造 `0`
6. 任务调度由 `ScheduleSpec` 描述，业务任务不直接管理全局调度器

## 运行时启动链路

当前启动流程：

1. `link_scraper.main`
   - 读取命令行参数
   - 调用 `run_application(...)`

2. `app.bootstrap`
   - `configure_logging()`
   - `Settings.load()`
   - `load_modules(settings)`
   - 创建 `AppScheduler`

3. `app.container`
   - 创建 Redis client
   - 连接 Neo4j
   - 连接 MySQL
   - 创建 `RedisPriorityQueue`
   - 创建 `RateLimiter`
   - 创建 `BatchManager`

4. `app.context`
   - 聚合共享依赖到 `AppContext`

5. `app.task_registry`
   - 注册各 module 暴露的 jobs

6. `app.scheduler`
   - 统一拉起并调度所有 job

当前调度模式：

1. `continuous`
   - 任务自身常驻运行
   - scheduler 负责拉起和异常恢复

2. `interval`
   - scheduler 按固定间隔执行 `run_once`

3. `manual`
   - 仅注册，不自动运行

## 公共运行时组件

### `Settings.load()`

统一从环境变量加载完整运行配置，覆盖：

1. MySQL
2. Neo4j
3. Redis
4. 网络限流
5. scheduler
6. allstarlink / aredn / brandmeister 各模块配置

### `AppContext`

当前注入的共享依赖：

1. `settings`
2. `redis_client`
3. `relational_storage_manager`
4. `graph_storage_manager`
5. `priority_queue`
6. `rate_limiter`
7. `batch_manager`

### `BatchManager`

职责：

1. 生成和复用小时级 `batch_no`
2. 让多个模块共享同一小时批次

### `RelationalStorageManager`

职责：

1. 管理 MySQL 连接
2. 执行查询、写入和事务

注意：

1. `initialize()` 当前不会自动建表
2. 默认假设 MySQL 表结构已存在
3. 初始化表结构需要手工执行 `resource/database/init.sql`

### `GraphStorageManager`

负责 Neo4j 连接与图写入。

### `RedisPriorityQueue`

当前主要服务于 AllStarLink 深抓链路，用于待抓节点的优先级调度。

## Source Modules

### AllStarLink

目录：

```text
src/link_scraper/modules/allstarlink/
├── jobs/
├── schedules/
├── services/
├── repositories/
├── source/
├── models/
└── module.py
```

职责：

1. 抓取在线节点列表
2. 抓取在线节点数量
3. 扫描节点拓扑
4. 深抓节点详情
5. 同步 MySQL / Neo4j

当前任务链路：

1. `allstarlink.node_topology`
   - 主生产链路
   - 扫描在线节点
   - 更新 `dim_nodes`
   - 将待深抓节点放入 Redis 优先级队列
   - worker 抓详情并同步 MySQL / Neo4j

2. `allstarlink.node_list_snapshot`
   - 每小时整点抓在线列表快照
   - 写入列表摘要与快照数据

3. `allstarlink.node_online_count`
   - 每小时整点抓当前在线数量

修改约定：

1. API 变化改 `modules/allstarlink/source/client.py`
2. 解析变化改 `modules/allstarlink/source/parser.py`
3. 领域映射改 `modules/allstarlink/source/mapper.py`
4. 持久化改 `repositories/` 与 `models/record/`
5. 业务链路改 `services/`

### AREDN

目录：

```text
src/link_scraper/modules/aredn/
├── jobs/
├── schedules/
├── services/
├── repositories/
├── source/
├── models/
├── mappers/
├── utils/
└── module.py
```

职责：

1. 抓取 `https://worldmap.arednmesh.org/data/out.json`
2. 解析 worldmap payload
3. 映射为 `ArednNodeSnapshot`
4. 做地理增强
5. 写入 ODS、DIM 和 Neo4j
6. 通过 Redis 运行锁支持恢复和重跑

当前任务链路：

1. `aredn.online_snapshot`
   - 抓取在线 worldmap 数据
   - 写入 `ods_aredn_node_online_count`
   - 追加写入 `ods_aredn_node_online_details`
   - upsert 写入 `dim_aredn_nodes_detail`
   - 同步 Neo4j 节点和 `CONNECTED_TO` 关系
   - 使用 Redis 运行锁与状态键控制恢复和重跑

AREDN 当前 Redis 键：

1. `aredn:online_snapshot:run_lock`
2. `aredn:online_snapshot:state`
3. `aredn:online_snapshot:current_batch`
4. `aredn:online_snapshot:last_success_batch`
5. `aredn:online_snapshot:last_failed_batch`

修改约定：

1. worldmap 抓取与重试改 `modules/aredn/source/client.py`
2. payload 解析改 `modules/aredn/source/parser.py`
3. domain 映射改 `modules/aredn/source/mapper.py`
4. DIM/ODS 字段抽取改 `modules/aredn/mappers/__init__.py`
5. MySQL / Neo4j 落库改 `modules/aredn/repositories/online_snapshot_repository.py`
6. 任务链路改 `modules/aredn/services/online_snapshot_service.py`
7. 整点调度与恢复逻辑改 `modules/aredn/jobs/online_snapshot_job.py`

### BrandMeister

目录：

```text
src/link_scraper/modules/brandmeister/
├── jobs/
├── schedules/
├── services/
├── repositories/
├── source/
├── models/
├── utils/
└── module.py
```

职责：

1. 抓取 master、device、cluster、talkgroup 数据
2. 保留每小时全量快照
3. 维护 DIM 最新态
4. 使用 Redis 运行锁控制当前小时批次状态

当前任务链路：

1. `brandmeister.device_master`
   - 抓取 master 与三类设备数据
   - 写入 ODS / DIM

2. `brandmeister.cluster`
   - 抓取 cluster 数据
   - 写入 ODS / DIM

3. `brandmeister.talkgroup`
   - 抓取 talkgroup 数据
   - 写入 ODS / DIM

BrandMeister 任务共性：

1. 使用 `BrandMeisterBaseJob`
2. 当前小时批次成功后等待下一小时
3. 若当前批次状态不是 `SUCCESS`，则继续本小时执行
4. 通过 Redis 锁避免并发重复执行

## 当前数据存储

### MySQL

已明确使用的核心表包括：

1. AllStarLink
   - `dim_nodes`
   - `ods_nodes_details`
   - `ods_asl_node_online_count`
   - `ods_asl_node_online_list`
   - `ods_asl_nodes_snapshot`

2. AREDN
   - `ods_aredn_node_online_count`
   - `ods_aredn_node_online_details`
   - `dim_aredn_nodes_detail`

3. BrandMeister
   - `dim_bm_master`
   - `dim_bm_device`
   - `dim_bm_cluster`
   - `dim_bm_talkgroup`
   - `ods_bm_master_all_1h`
   - `ods_bm_device_all_1h`
   - `ods_bm_device_online_count_all_1h`
   - `ods_bm_cluster_all_1h`
   - `ods_bm_talkgroup_all_1h`

AREDN 当前落库策略：

1. `ods_aredn_node_online_count` 插入在线数量
2. `ods_aredn_node_online_details` 追加保存批次历史
3. `dim_aredn_nodes_detail` 保存节点最新态
4. `ods + dim` 在同一个 MySQL 事务中完成

BrandMeister 当前落库策略：

1. ODS 记录每小时全量快照
2. DIM 保留最新态
3. 按任务粒度分别维护 master / device / cluster / talkgroup

### Neo4j

当前约定：

1. 节点标签通常使用 `Node`
2. 关系标签通常使用 `CONNECTED_TO`
3. 图按批次隔离，不做简单滚动覆盖
4. AllStarLink 节点 `unique_id = {node_id}_{batch_no}`
5. AREDN 节点 `unique_id = {name}_{batch_no}`

### Redis

当前主要用途：

1. AllStarLink 优先级队列
2. 小时级批次注册表 `batch:hour:<YYYYMMDDHH>`
3. AREDN 运行锁与状态键
4. BrandMeister 任务锁与状态键

## 启动方式

安装依赖：

```bash
pip install -r requirements_neo4j.txt
```

启动前初始化：

1. 准备 MySQL / Neo4j / Redis
2. 在 MySQL 中创建数据库
3. 手工执行 `resource/database/init.sql`

运行项目：

```bash
cd src
python -m link_scraper.main [rate_limit] [delay_max] [delay_min] [cooldown]
```

参数均可选，默认从环境变量读取。

## 关键环境变量

网络与限流：

1. `RATE_LIMIT`
2. `RATE_LIMIT_WINDOW`
3. `MAX_RETRIES`
4. `RETRY_BACKOFF`
5. `REQUEST_DELAY_MIN`
6. `REQUEST_DELAY_MAX`
7. `REQUEST_TIMEOUT_SECONDS`
8. `COOLDOWN_429`

调度器：

1. `SCHEDULER_SHUTDOWN_TIMEOUT_SECONDS`
2. `SCHEDULER_MAX_TOTAL_JOBS`
3. `ENABLED_MODULES`

数据库：

1. `MYSQL_HOST`
2. `MYSQL_USER`
3. `MYSQL_PASSWORD`
4. `MYSQL_DATABASE`
5. `MYSQL_CHARSET`
6. `NEO4J_URI`
7. `NEO4J_USER`
8. `NEO4J_PASSWORD`
9. `REDIS_HOST`
10. `REDIS_PORT`
11. `REDIS_PASSWORD`
12. `REDIS_DB`

AllStarLink 相关：

1. `ALLSTARLINK_ENABLED`
2. `ALLSTARLINK_MAX_PARALLEL_JOBS`
3. `ALLSTARLINK_NODE_TOPOLOGY_ENABLED`
4. `ALLSTARLINK_NODE_TOPOLOGY_MODE`
5. `ALLSTARLINK_NODE_TOPOLOGY_TIMEOUT_SECONDS`
6. `ALLSTARLINK_NODE_TOPOLOGY_COOLDOWN_SECONDS`
7. `ALLSTARLINK_NODE_TOPOLOGY_MAX_CONSECUTIVE_FAILURES`
8. `ALLSTARLINK_NODE_LIST_SNAPSHOT_ENABLED`
9. `ALLSTARLINK_NODE_LIST_SNAPSHOT_MODE`
10. `ALLSTARLINK_NODE_LIST_SNAPSHOT_TIMEOUT_SECONDS`
11. `ALLSTARLINK_NODE_LIST_SNAPSHOT_COOLDOWN_SECONDS`
12. `ALLSTARLINK_NODE_LIST_SNAPSHOT_MAX_CONSECUTIVE_FAILURES`
13. `ALLSTARLINK_NODE_ONLINE_COUNT_ENABLED`
14. `ALLSTARLINK_NODE_ONLINE_COUNT_MODE`
15. `ALLSTARLINK_NODE_ONLINE_COUNT_TIMEOUT_SECONDS`
16. `ALLSTARLINK_NODE_ONLINE_COUNT_COOLDOWN_SECONDS`
17. `ALLSTARLINK_NODE_ONLINE_COUNT_MAX_CONSECUTIVE_FAILURES`

AREDN 相关：

1. `AREDN_ENABLED`
2. `AREDN_MAX_PARALLEL_JOBS`
3. `AREDN_ONLINE_JSON_URL`
4. `AREDN_REQUEST_TIMEOUT_SECONDS`
5. `AREDN_ONLINE_SNAPSHOT_ENABLED`
6. `AREDN_ONLINE_SNAPSHOT_MODE`
7. `AREDN_ONLINE_SNAPSHOT_INTERVAL_SECONDS`
8. `AREDN_ONLINE_SNAPSHOT_TIMEOUT_SECONDS`
9. `AREDN_ONLINE_SNAPSHOT_COOLDOWN_SECONDS`
10. `AREDN_ONLINE_SNAPSHOT_MAX_CONSECUTIVE_FAILURES`

BrandMeister 相关：

1. `BRANDMEISTER_ENABLED`
2. `BRANDMEISTER_MAX_PARALLEL_JOBS`
3. `BRANDMEISTER_REALTIME_URL`
4. `BRANDMEISTER_API_BASE_URL`
5. `BRANDMEISTER_REQUEST_TIMEOUT_SECONDS`
6. `BRANDMEISTER_TALKGROUP_BATCH_SIZE`
7. `BRANDMEISTER_DEVICE_MASTER_ENABLED`
8. `BRANDMEISTER_DEVICE_MASTER_MODE`
9. `BRANDMEISTER_DEVICE_MASTER_INTERVAL_SECONDS`
10. `BRANDMEISTER_DEVICE_MASTER_TIMEOUT_SECONDS`
11. `BRANDMEISTER_DEVICE_MASTER_COOLDOWN_SECONDS`
12. `BRANDMEISTER_DEVICE_MASTER_MAX_CONSECUTIVE_FAILURES`
13. `BRANDMEISTER_CLUSTER_ENABLED`
14. `BRANDMEISTER_CLUSTER_MODE`
15. `BRANDMEISTER_CLUSTER_INTERVAL_SECONDS`
16. `BRANDMEISTER_CLUSTER_TIMEOUT_SECONDS`
17. `BRANDMEISTER_CLUSTER_COOLDOWN_SECONDS`
18. `BRANDMEISTER_CLUSTER_MAX_CONSECUTIVE_FAILURES`
19. `BRANDMEISTER_TALKGROUP_ENABLED`
20. `BRANDMEISTER_TALKGROUP_MODE`
21. `BRANDMEISTER_TALKGROUP_INTERVAL_SECONDS`
22. `BRANDMEISTER_TALKGROUP_TIMEOUT_SECONDS`
23. `BRANDMEISTER_TALKGROUP_COOLDOWN_SECONDS`
24. `BRANDMEISTER_TALKGROUP_MAX_CONSECUTIVE_FAILURES`

## 测试

运行所有测试：

```bash
python -m unittest discover -s tests
```

运行单个测试文件：

```bash
python -m unittest tests.test_aredn_client
```

运行指定测试：

```bash
python -m unittest tests.test_v3_modules tests.test_services tests.test_snapshot_scanner
```

测试覆盖当前至少包括：

1. client
2. mapper
3. repository
4. service
5. job
6. scanner
7. manager

新增测试时：

1. 放在 `tests/`
2. 命名遵循 `test_{component}_{behavior}.py`
3. 外部依赖一律 mock

## 开发约定

修改 source module 时优先保持以下链路清晰：

1. `source/client.py` 抓原始响应
2. `source/parser.py` 转 payload
3. `source/mapper.py` 转 domain
4. `mappers/` 或 `models/record/` 转 record
5. `repositories/` 写入数据库
6. `services/` 编排业务流程
7. `jobs/` 管理任务执行方式

提交实现时优先检查：

1. 是否破坏小时级 `batch_no` 共享约定
2. 是否破坏 ODS 与 DIM 的职责边界
3. 是否在值未知时错误写入默认 `0`
4. 是否引入跨存储分布式事务假设
5. 是否把 source 特有逻辑泄漏到 `app/` 或 `config/`

## 故障排查

连接失败时优先检查：

1. MySQL / Neo4j / Redis 是否可连
2. 环境变量是否完整
3. 目标端口和防火墙
4. MySQL 表结构是否已初始化

遇到限流时：

1. 调低 `RATE_LIMIT`
2. 增大 `REQUEST_DELAY_MIN / REQUEST_DELAY_MAX`
3. 增大 `COOLDOWN_429`

批次异常时：

1. 检查系统时间
2. 检查 Redis 中的 `batch:hour:<YYYYMMDDHH>`
3. 检查各模块的状态键和日志

调试日志时可设置：

```bash
LOG_LEVEL=DEBUG
```

重点日志模块：

1. `link_scraper.modules.allstarlink.source.client`
2. `link_scraper.modules.aredn.source.client`
3. `link_scraper.modules.brandmeister.source.rest_client`
4. `link_scraper.app.scheduler`
5. `link_scraper.task_queue`

## 重要说明

1. 所有模块共享小时级 `batch_no`
2. Neo4j 采用按批次保留历史快照的设计
3. AREDN 启动恢复时，若发现旧 `running/failed` 状态，会优先清理 stale lock 后重跑
4. BrandMeister 当前按任务维度维护运行锁与状态
5. MySQL 与 Neo4j 不做跨存储分布式事务
6. 不要依赖旧实现或仓库外历史脚本指导新开发
