# CLAUDE.md

本文件用于说明 `py_scraper` 当前源码结构与开发约定。若文档与 `src/link_scraper/` 实际实现冲突，以源码为准。

## 项目概述

这是一个基于 Python 的链路数据采集项目，当前采用 V3 模块化架构，已接入两个数据源模块：

1. `allstarlink`
2. `aredn`

系统运行时依赖：

1. MySQL
2. Neo4j
3. Redis

`scraperV1/` 为旧实现，仅供参考；当前生产代码以 `src/link_scraper/` 为准。

## 当前源码目录

```text
src/link_scraper/
├── app/                     # 启动、容器、上下文、任务注册、调度器
├── config/                  # 全局配置与环境变量加载
├── database/                # MySQL / Neo4j 基础连接管理
├── modules/
│   ├── allstarlink/         # AllStarLink 模块
│   └── aredn/               # AREDN 模块
├── sources/                 # source 组件工厂
├── task_queue/              # Redis 优先级队列
└── utils/                   # BatchManager、GeoEnricher、RateLimiter、Logger
```

AREDN 模块当前结构：

```text
src/link_scraper/modules/aredn/
├── jobs/                    # online_snapshot_job.py
├── schedules/               # online_snapshot_schedule.py
├── services/                # online_snapshot_service.py
├── repositories/            # online_snapshot_repository.py
├── source/                  # client / parser / mapper
├── models/                  # payload / domain / record
├── mappers/                 # domain -> record 映射
├── utils/                   # callsign 提取等辅助工具
└── module.py                # 模块注册入口
```

## 核心架构原则

1. 生产实现只看 `src/link_scraper/`。
2. 每个数据源模块自包含 `jobs / schedules / services / repositories / source / models`。
3. 全局层只负责通用运行时能力，不承载数据源特有逻辑。
4. 优先保留 ODS 原始数据，再抽取 DIM 当前态。
5. 当值未知时写 `NULL`，不要伪造 `0`。

## 启动方式

安装依赖：

```bash
pip install -r requirements_neo4j.txt
```

运行项目：

```bash
cd src
python -m link_scraper.main [rate_limit] [delay_max] [delay_min] [cooldown]
```

参数均可选，默认从环境变量读取。

## 关键环境变量

网络与限流：

1. `RATE_LIMIT`
2. `REQUEST_DELAY_MIN`
3. `REQUEST_DELAY_MAX`
4. `COOLDOWN_429`

调度器：

1. `SCHEDULER_SHUTDOWN_TIMEOUT_SECONDS`
2. `SCHEDULER_MAX_TOTAL_JOBS`
3. `ENABLED_MODULES`

数据库：

1. `MYSQL_HOST`
2. `MYSQL_USER`
3. `MYSQL_PASSWORD`
4. `MYSQL_DATABASE`
5. `NEO4J_URI`
6. `NEO4J_USER`
7. `NEO4J_PASSWORD`
8. `REDIS_HOST`
9. `REDIS_PORT`
10. `REDIS_PASSWORD`

AREDN 相关：

1. `AREDN_ENABLED`
2. `AREDN_ONLINE_JSON_URL`
3. `AREDN_REQUEST_TIMEOUT_SECONDS`
4. `AREDN_ONLINE_SNAPSHOT_ENABLED`
5. `AREDN_ONLINE_SNAPSHOT_MODE`
6. `AREDN_ONLINE_SNAPSHOT_INTERVAL_SECONDS`
7. `AREDN_ONLINE_SNAPSHOT_TIMEOUT_SECONDS`
8. `AREDN_ONLINE_SNAPSHOT_COOLDOWN_SECONDS`
9. `AREDN_ONLINE_SNAPSHOT_MAX_CONSECUTIVE_FAILURES`

AllStarLink 相关：

1. `ALLSTARLINK_ENABLED`
2. `ALLSTARLINK_MAX_PARALLEL_JOBS`
3. `ALLSTARLINK_NODE_TOPOLOGY_ENABLED`
4. `ALLSTARLINK_NODE_TOPOLOGY_MODE`
5. `ALLSTARLINK_NODE_LIST_SNAPSHOT_ENABLED`
6. `ALLSTARLINK_NODE_LIST_SNAPSHOT_MODE`
7. `ALLSTARLINK_NODE_LIST_SNAPSHOT_INTERVAL_SECONDS`

## 当前任务链路

### AllStarLink

1. `allstarlink.node_topology`
   - 主生产链路
   - 扫描在线节点
   - 更新 `dim_nodes`
   - 将待深抓节点放入 Redis 优先级队列
   - Worker 抓详情并同步 MySQL / Neo4j

2. `allstarlink.node_list_snapshot`
   - 定时抓在线列表
   - 写小时级快照摘要

3. `allstarlink.node_online_count`
   - 定时抓在线数量

### AREDN

1. `aredn.online_snapshot`
   - 抓取 `https://worldmap.arednmesh.org/data/out.json`
   - 解析 worldmap payload
   - 映射为 `ArednNodeSnapshot`
   - 做地理增强
   - 写入 `ods_aredn_node_online_count`
   - 追加写入 `ods_aredn_node_online_details`
   - upsert 写入 `dim_aredn_nodes_detail`
   - 同步 Neo4j 节点与 `CONNECTED_TO` 关系
   - 使用 Redis 运行锁与状态键控制恢复和重跑

AREDN 任务是 `continuous` 模式，但在 job 内部自行对齐到整点执行。

## 当前数据存储

### MySQL

已明确使用的表包括：

1. `dim_nodes`
2. `ods_nodes_details`
3. `ods_asl_node_online_count`
4. `ods_asl_node_online_list`
5. `ods_asl_nodes_snapshot`
6. `ods_aredn_node_online_count`
7. `ods_aredn_node_online_details`
8. `dim_aredn_nodes_detail`

AREDN 当前落库策略：

1. `ods_aredn_node_online_count` 插入在线数量
2. `ods_aredn_node_online_details` 追加保存批次历史
3. `dim_aredn_nodes_detail` 保存节点最新态
4. `ods + dim` 在同一个 MySQL 事务中完成

`dim_aredn_nodes_detail` 当前从源码可确认的结构化字段包括：

1. `name`
2. `callsign`
3. `lat`
4. `lon`
5. `mlat`
6. `mlon`
7. `gridsquare`
8. `lastseen`
9. `firstseen`
10. `device_model`
11. `board_id`
12. `hardware`
13. `firmware_mfg`
14. `firmware_version`
15. `mesh_gateway`
16. `mesh_supernode`
17. `description`
18. `active_tunnel_count`
19. `legacy_tunnel_count`
20. `wireguard_tunnel_count`
21. `rf_status`
22. `rf_mode`
23. `uptime`
24. `dtdlink_ip`
25. `freememory`
26. `node_details`
27. `tunnels`
28. `meshrf`
29. `sysinfo`
30. `interfaces`
31. `batch_no`

当前约定：

1. `dim_aredn_nodes_detail` 依赖 `name` 唯一键做 upsert
2. `firstseen` 在 upsert 时保留更早值
3. `dtdlink_ip` 取自 `interfaces` 中 `name=br-dtdlink` 的 `ip`
4. `dtdlink_ip` 不是节点唯一主 IP，允许为空

### Neo4j

1. 节点标签使用 `Node`
2. 关系标签使用 `CONNECTED_TO`
3. 图按批次隔离，不做滚动覆盖
4. AllStarLink 节点 `unique_id = {node_id}_{batch_no}`
5. AREDN 节点 `unique_id = {name}_{batch_no}`

### Redis

1. AllStarLink 优先级队列
2. 小时级批次注册表 `batch:hour:<YYYYMMDDHH>`
3. AREDN 运行锁与状态键

AREDN 当前 Redis 键：

1. `aredn:online_snapshot:run_lock`
2. `aredn:online_snapshot:state`
3. `aredn:online_snapshot:current_batch`
4. `aredn:online_snapshot:last_success_batch`
5. `aredn:online_snapshot:last_failed_batch`

## 模型与映射

模型分三层：

1. Payload Models
2. Domain Models
3. Record Models

通用映射链路：

1. `source/client.py` 抓原始响应
2. `source/parser.py` 转 payload
3. `source/mapper.py` 转 domain
4. `mappers/__init__.py` 转 record
5. `repositories/` 写入数据库

AREDN 当前 record 侧包括：

1. `ArednOnlineCountRecord`
2. `ArednOnlineDetailRecord`
3. `ArednDimDetailRecord`
4. `ArednGraphNodeRecord`
5. `ArednGraphLinkRecord`

## 关键运行时组件

1. `Settings.load()`：从环境变量加载完整配置
2. `AppContext`：注入 Redis、MySQL、Neo4j、BatchManager 等共享依赖
3. `TaskRegistry`：注册所有模块任务
4. `AppScheduler`：统一调度已启用模块的 jobs
5. `BatchManager`：生成和复用小时级批次号
6. `RelationalStorageManager.execute_transaction(...)`：MySQL 单事务执行多条写语句
7. `GraphStorageManager`：Neo4j 读写封装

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

## 开发约定

修改 AllStarLink 模块时：

1. API 变化改 `modules/allstarlink/source/client.py`
2. 解析变化改 `modules/allstarlink/source/parser.py`
3. 领域映射改 `modules/allstarlink/source/mapper.py`
4. 持久化改 `repositories/` 与 `models/record/`
5. 业务链路改 `services/`

修改 AREDN 模块时：

1. worldmap 抓取与重试改 `modules/aredn/source/client.py`
2. payload 解析改 `modules/aredn/source/parser.py`
3. domain 映射改 `modules/aredn/source/mapper.py`
4. DIM/ODS 字段抽取改 `modules/aredn/mappers/__init__.py`
5. MySQL / Neo4j 落库改 `modules/aredn/repositories/online_snapshot_repository.py`
6. 任务链路改 `modules/aredn/services/online_snapshot_service.py`
7. 整点调度与恢复逻辑改 `modules/aredn/jobs/online_snapshot_job.py`

新增测试时：

1. 放在 `tests/`
2. 命名遵循 `test_{component}_{behavior}.py`
3. 外部依赖一律 mock

## 重要说明

1. 所有模块共享小时级 `batch_no`
2. Neo4j 采用按批次保留历史快照的设计
3. AREDN 启动恢复时，若发现旧 `running/failed` 状态，会优先清理 stale lock 后重跑
4. MySQL 与 Neo4j 不做跨存储分布式事务
5. 不要依赖 `scraperV1/` 的实现细节指导新开发

## 故障排查

连接失败时优先检查：

1. MySQL / Neo4j / Redis 是否可连
2. 环境变量是否完整
3. 目标端口和防火墙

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
3. `link_scraper.app.scheduler`
4. `link_scraper.task_queue`
