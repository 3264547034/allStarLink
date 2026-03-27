# CLAUDE.md

本文件为 Claude Code (claude.ai/code) 在此代码仓库中工作时提供指导。

## 项目概述

这是一个基于 Python 的链路数据爬虫项目，采用模块化架构设计以支持多数据源。当前已接入 AllStarLink 和 AREDN，项目通过 ETL 流程处理后存储到 MySQL、Neo4j（图数据库）和 Redis。

**当前状态**：项目已完成 V3 重构（2026-03-14），从单体结构演进为模块化、数据源无关的架构。

## 核心架构原则

1. **主实现代码**：所有当前生产代码位于 `src/link_scraper/`。`scraperV1/` 中的遗留代码仅供历史参考，不应作为开发依据。
2. **模块化设计**：每个数据源（如 AllStarLink）是一个自包含的模块，拥有独立的 jobs、services、repositories、models 和 source adapters。
3. **精简全局框架**：全局层（`app/`、`config/`、`database/`）只提供共享的运行时能力——启动引导、调度和数据库连接。
4. **数据源独立性**：框架设计支持多个链路数据源，当前已落地 `allstarlink` 和 `aredn` 两个模块。

## 目录结构

```
src/link_scraper/
├── app/                 # 应用框架（启动、容器、调度器）
├── config/              # 全局运行配置
├── database/            # 数据库连接管理器（MySQL、Neo4j）
├── modules/
│   ├── allstarlink/     # AllStarLink 模块（已完整实现）
│   │   ├── jobs/        # 任务实现
│   │   ├── schedules/   # 任务调度配置
│   │   ├── services/    # 业务逻辑（抓取、解析、worker、scanner）
│   │   ├── repositories/# 数据持久化层
│   │   ├── source/      # AllStarLink 的 API 客户端、解析器、映射器
│   │   ├── models/      # payload、domain、record 模型
│   │   └── module.py    # 模块注册
│   └── aredn/           # AREDN 模块（已实现）
├── task_queue/          # 基于 Redis 的优先级队列
└── utils/               # 共享工具（logger、rate_limiter、batch_manager）
```

## 运行应用

### 安装依赖

```bash
pip install -r requirements_neo4j.txt
```

### 运行爬虫

```bash
cd src
python -m link_scraper.main [rate_limit] [delay_max] [delay_min] [cooldown]
```

参数（全部可选）：
- `rate_limit`：每分钟请求数（默认从环境变量 `RATE_LIMIT=10` 读取）
- `delay_max`：请求间最大延迟秒数（默认从环境变量 `REQUEST_DELAY_MAX=6.0` 读取）
- `delay_min`：请求间最小延迟秒数（默认从环境变量 `REQUEST_DELAY_MIN=4.0` 读取）
- `cooldown`：遇到速率限制时的冷却时间（默认从环境变量 `COOLDOWN_429=60` 读取）

示例：
```bash
python -m link_scraper.main 10 6.0 4.0 60
```

### 环境变量

可通过环境变量覆盖配置：

**网络/速率限制：**
- `RATE_LIMIT`：每分钟请求数（默认：10）
- `REQUEST_DELAY_MIN`：请求间最小延迟秒数（默认：4.0）
- `REQUEST_DELAY_MAX`：请求间最大延迟秒数（默认：6.0）
- `COOLDOWN_429`：收到 429 速率限制时的冷却时间（默认：60）

**调度器：**
- `SCHEDULER_SHUTDOWN_TIMEOUT_SECONDS`：优雅关闭超时时间（默认：30）
- `SCHEDULER_MAX_TOTAL_JOBS`：最大并发任务数（默认：10）
- `ENABLED_MODULES`：启用的模块列表，逗号分隔（默认：`allstarlink,aredn`）

**AllStarLink 模块：**
- `ALLSTARLINK_ENABLED`：启用 AllStarLink 模块（默认：true）
- `ALLSTARLINK_MAX_PARALLEL_JOBS`：AllStarLink 内最大并行任务数（默认：2）
- `ALLSTARLINK_NODE_TOPOLOGY_ENABLED`：启用拓扑爬取（默认：true）
- `ALLSTARLINK_NODE_TOPOLOGY_MODE`：模式 "continuous" 或 "interval"（默认：continuous）
- `ALLSTARLINK_NODE_LIST_SNAPSHOT_ENABLED`：启用列表快照（默认：true）
- `ALLSTARLINK_NODE_LIST_SNAPSHOT_MODE`：模式 "continuous" 或 "interval"（默认：interval）
- `ALLSTARLINK_NODE_LIST_SNAPSHOT_INTERVAL_SECONDS`：快照间隔秒数（默认：3600）

**AREDN 模块：**
- `AREDN_ENABLED`：启用 AREDN 模块（默认：true）
- `AREDN_ONLINE_JSON_URL`：AREDN worldmap 聚合快照地址
- `AREDN_REQUEST_TIMEOUT_SECONDS`：AREDN 聚合接口请求超时（默认：600）
- `AREDN_ONLINE_SNAPSHOT_ENABLED`：启用 AREDN 快照任务（默认：true）
- `AREDN_ONLINE_SNAPSHOT_MODE`：模式 "continuous"（默认）
- `AREDN_ONLINE_SNAPSHOT_INTERVAL_SECONDS`：整点快照间隔秒数（默认：3600）
- `AREDN_ONLINE_SNAPSHOT_COOLDOWN_SECONDS`：任务失败后的冷却时间

### 环境配置

数据库连接必需的环境变量：
- `NEO4J_URI`：Neo4j 连接地址（如：bolt://localhost:7687）
- `NEO4J_USER`：Neo4j 用户名
- `NEO4J_PASSWORD`：Neo4j 密码
- `REDIS_HOST`：Redis 主机地址
- `REDIS_PORT`：Redis 端口
- `REDIS_PASSWORD`：Redis 密码
- `MYSQL_HOST`：MySQL 主机地址
- `MYSQL_USER`：MySQL 用户名
- `MYSQL_PASSWORD`：MySQL 密码
- `MYSQL_DATABASE`：MySQL 数据库名

日志控制：
- `LOG_LEVEL`：日志级别（DEBUG、INFO、WARNING、ERROR，默认：INFO）

### Docker 部署

构建镜像：
```bash
docker build -t neo4j-scraper ./src
```

使用 Docker 运行：
```bash
docker run -d \
  --name neo4j-scraper \
  -e RATE_LIMIT=10 \
  -e LOG_LEVEL=INFO \
  neo4j-scraper
```

完整 Docker 部署指南参见 `src/docker_readme.md`。

## 测试

运行所有测试：
```bash
python -m unittest discover -s tests
```

运行单个测试文件：
```bash
python -m unittest tests.test_allstarlink_client
```

运行特定测试：
```bash
python -m unittest tests.test_allstarlink_client.TestClassName.test_method_name
```

当前测试套件：44 个测试，覆盖 clients、mappers、repositories、services、jobs 和 scanner 逻辑。

## 数据流架构

### 当前主要任务

1. **allstarlink.node_topology**（continuous 模式）：主生产流水线
   - Scanner 从 API 抓取在线节点列表
   - 更新 MySQL `dim_nodes` 表的连接数和在线状态
   - 将 `link_count > 1` 的节点加入 Redis 优先级队列
   - Worker 消费队列，抓取节点详情，解析拓扑
   - 写入 Neo4j 图（节点 + 关系）和 MySQL（dim + ODS 表）

2. **allstarlink.node_list_snapshot**（interval 模式，每 3600 秒）：轻量级监控
   - 定期抓取在线节点列表
   - 生成当前小时摘要并写入 Redis
   - 摘要包含 `batch_no + status`
   - 当 topology 队列清空后，当前批次摘要会被标记为 `success`

3. **aredn.online_snapshot**（continuous 模式，任务内整点对齐）
   - 抓取 AREDN `out.json`
   - 统计在线节点数并写入 MySQL
   - 追加写入 MySQL 在线详情历史
   - 写入 Neo4j 节点与关系，按批次保留历史图快照
   - 使用 Redis 运行锁和状态记录控制恢复

### 数据存储层

**MySQL 表：**
- `dim_nodes`：节点维度表（最新状态，upsert 操作）
- `ods_nodes_details`：ODS 明细快照表，包含 batch_no
- `ods_aredn_node_online_details`：AREDN 在线详情历史表，按 `name + batch_no` 追加
- `ods_aredn_node_online_count`：AREDN 在线数量统计表，`timestamp` 使用本地抓取时间

**Neo4j：**
- 节点：`Node` 类型，unique_id = `{node_id}_{batch_no}`
- 关系：`CONNECTED_TO`，包含连接元数据
- 注意：图按批次隔离，不是滚动更新
- AREDN 同样按 `name_batch_no` 保留多批次图快照，不再替换式清空历史

**Redis：**
- 优先级队列，存储待抓取详情的节点 ID
- `batch:hour:<YYYYMMDDHH>` 小时级批次号注册表
- AllStarLink 最新快照摘要
- AREDN 运行锁、状态和最近成功/失败批次

## 模型与映射器

**三种模型类型：**
1. **Payload Models**（`models/payload/`）：原始 API 响应结构
2. **Domain Models**（`models/domain/`）：业务逻辑表示
3. **Record Models**（`models/record/`）：数据库持久化结构

**映射流程：**
- Source parser → Payload models
- Source mapper → Domain models
- Repository mapper → Record models → Database

## 关键设计决策

来自 `documents/规范文档/DECISIONS.md`：

1. **D-001**：使用 `src/link_scraper` 作为权威代码库，不使用遗留代码。
2. **D-003**：子节点没有统计数据时写入 `null`，不写伪造的 `0` 值。
3. **D-004**：子节点更新时不覆盖 MySQL 中的 `current_link_count`。
4. **D-005/D-006**：ODS `links` 字段存储 `stats.data.nodes` 为 JSON 字符串。
5. **D-007/D-008**：Neo4j 节点包含 `apprptuptime`；子节点更新时保留已有统计字段。
6. **D-009**：Neo4j 节点包含 `siteName` 属性。
7. **D-011**：Neo4j 采用基于批次的节点实例化（`{node_id}_{batch_no}`）。

## 添加新数据源

添加新数据源模块的步骤：

1. 创建 `modules/{source_name}/` 目录结构
2. 在 `module.py` 中实现 `SourceModule` 协议
3. 定义数据源特定的模型（payload、domain、record）
4. 实现 source adapter（client、parser、mapper）
5. 创建继承 `ScheduledJob` 协议的 jobs
6. 创建返回 job 实例的 schedules
7. 在模块的 `module.py` 中注册
8. 通过环境变量启用

参考 `modules/allstarlink/` 和 `modules/aredn/` 作为两个已落地示例。

## 配置管理

所有配置集中在 `src/link_scraper/config/settings.py`：

- `Settings.load()` 从环境变量加载配置，带默认值
- 数据库连接（MySQL、Neo4j、Redis）
- 网络/速率限制设置
- 模块特定配置在 `AllStarLinkRuntimeConfig` 和 `ArednRuntimeConfig` 下
- 任务调度配置在 `TaskScheduleConfig` 下

## 重要说明

1. **顺序处理**：Worker 顺序处理队列项，带速率限制和随机延迟，避免压垮源 API。

2. **批次号**：当前统一使用 `batch:hour:<YYYYMMDDHH>` 作为小时级批次注册表，各模块在同一小时内共享同一个 `batch_no`。

3. **优雅关闭**：应用处理 `KeyboardInterrupt`，在配置的超时时间内优雅关闭。

4. **Null vs Zero**：未知值始终使用 `null`，绝不伪造零值。这对数据完整性至关重要。

5. **子节点**：当节点作为另一节点的子节点/连接出现但尚未直接爬取时，会创建"占位符"节点，包含最少数据。后续爬取时补全完整详情。

6. **不清理离线节点**：Scanner 不删除离线节点，只更新 `is_active` 状态。
7. **AREDN 恢复**：AREDN 启动时若发现 `state in {running, failed}`，会优先清理 stale lock 后补跑；若锁仍存在则按 `10s` 退避。

## 常见开发模式

修改 AllStarLink 模块时：

1. **API 变更**：更新 `source/client.py` 和对应的 payload models
2. **解析逻辑**：修改 `source/parser.py`
3. **领域映射**：调整 `source/mapper.py`
4. **持久化**：更新 repositories 和 record models
5. **业务逻辑**：修改 `services/` 中的服务

添加测试时：
- 放在项目根目录的 `tests/` 目录
- 使用描述性命名：`test_{component}_{function}.py`
- Mock 外部依赖（Redis、MySQL、Neo4j）

## 已知限制

来自 `documents/规范文档/KNOWN_LIMITATIONS.md`：

1. Neo4j 图按批次隔离，不是连续滚动更新
2. 子节点完整性未显式建模
3. 单模块内无并发任务控制
4. MySQL 与 Neo4j 的批次历史会持续增长，需要后续归档策略

## 文档

`documents/` 中的关键文档：
- `架构文档/README_LINK_SCRAPER_ARCHITECTURE.md`：旧架构（V3 之前）
- `需求文档/数据源模块化V3-2026-03-14/README_SOURCE_MODULARIZATION_V3_PLAN.md`：V3 重构结果
- `规范文档/DECISIONS.md`：设计决策
- `规范文档/KNOWN_LIMITATIONS.md`：当前限制

当文档与源码冲突时，始终以当前源码为准（D-002）。

## 故障排查

### 连接问题

如果应用启动失败，检查：
1. MySQL、Neo4j、Redis 是否已启动并可连接
2. 环境变量中的数据库连接配置是否正确
3. 防火墙是否阻止了数据库端口

### 速率限制

如果频繁收到 429 错误：
- 增加 `REQUEST_DELAY_MIN` 和 `REQUEST_DELAY_MAX`
- 减小 `RATE_LIMIT`
- 增加 `COOLDOWN_429` 冷却时间

### Redis 队列堆积

如果 Redis 队列中任务堆积：
- 检查 worker 是否正常运行
- 检查日志中是否有重复的错误
- 考虑临时调整速率限制参数以加快处理

### 批次号问题

所有模块共享小时级批次号 `batch:hour:<YYYYMMDDHH>`。如果批次数据不一致：
- 检查系统时间是否正确
- 检查 Redis 中的批次注册表键是否存在
- 查看各模块的批次状态记录

### 日志调试

将 `LOG_LEVEL=DEBUG` 以查看详细的请求、响应和数据处理日志。重要日志模块：
- `link_scraper.modules.allstarlink.source.client`：AllStarLink API 请求
- `link_scraper.modules.aredn.source.client`：AREDN API 请求
- `link_scraper.app.scheduler`：任务调度
- `link_scraper.task_queue`：队列操作
