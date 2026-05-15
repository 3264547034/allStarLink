# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概览

AllStarLink 数据采集爬虫系统，负责从多个业余无线电网络数据源（AllStarLink、AREDN、BrandMeister）采集节点拓扑数据，并存储到 MySQL 和 Neo4j。

**技术栈：**
- Python 3.14+ (asyncio 异步编程)
- aiohttp (异步 HTTP 客户端)
- Redis (任务队列 + 批次管理 + 状态缓存)
- MySQL (ODS + DIM 层数据存储)
- Neo4j (图数据库，可选)

**核心特性：**
- 模块化数据源架构（按数据源隔离）
- 基于 Redis 的优先级任务队列
- 统一调度器支持 continuous/interval/manual 三种模式
- 限流器控制请求速率
- 批次管理器按小时生成全局批次号
- 地理位置增强（Redis 缓存）

## 常用命令

```bash
# 安装依赖
pip install -r requirements_neo4j.txt

# 启动爬虫（默认配置）
python src/link_scraper/main.py

# 启动爬虫（自定义限流参数）
python src/link_scraper/main.py <rate_limit> <delay_max> <delay_min> <cooldown>
# 示例：python src/link_scraper/main.py 20 3.5 3.0 30

# 运行单元测试
pytest tests/

# 查看日志级别
export LOG_LEVEL=DEBUG  # 可选：DEBUG, INFO, WARNING, ERROR
python src/link_scraper/main.py
```

## 项目结构

```
src/link_scraper/
├── app/                        # 应用启动与基础设施层
│   ├── bootstrap.py            # 应用启动入口，加载模块、构建上下文
│   ├── container.py            # DI 容器，负责基础设施实例化（Redis/MySQL/Neo4j）
│   ├── context.py              # 应用上下文，持有所有共享资源
│   ├── contracts.py            # 接口定义（SourceModule, ScheduledJob）
│   ├── scheduler.py            # 统一调度器，支持 continuous/interval/manual 模式
│   └── task_registry.py        # 任务注册表，收集各模块的 Job
│
├── config/                     # 配置管理
│   ├── settings.py             # 配置类定义（Neo4j/Redis/MySQL/网络/任务调度）
│   └── constants.py            # 常量定义
│
├── database/                   # 数据库管理器
│   ├── mysql_manager.py        # MySQL 连接池与 ODS/DIM 写入
│   ├── neo4j_manager.py        # Neo4j 驱动封装
│   └── base.py                 # 抽象基类
│
├── task_queue/                 # Redis 任务队列
│   └── priority_queue.py       # 基于 Redis ZSET 的优先级队列
│
├── utils/                      # 公共工具
│   ├── batch_manager.py        # 批次号管理器（按小时生成全局批次号）
│   ├── rate_limiter.py         # 令牌桶限流器
│   ├── geo_enricher.py         # 地理位置增强（Redis 缓存）
│   └── logger.py               # 日志配置
│
├── sources/                    # 数据源客户端与解析器工厂
│   ├── client.py               # HTTP 客户端工厂
│   └── mapper.py               # 数据解析器工厂
│
└── modules/                    # 按数据源拆分的业务模块
    ├── allstarlink/            # AllStarLink 数据源
    │   ├── module.py           # 模块入口，注册所有 Job
    │   ├── jobs/               # 任务入口（Job 层）
    │   │   ├── node_topology_job.py           # 节点拓扑任务
    │   │   ├── node_list_snapshot_job.py      # 节点列表快照任务
    │   │   ├── node_online_count_job.py       # 在线节点计数任务
    │   │   └── node_detail_backfill_job.py    # 节点详情补全任务
    │   ├── schedules/          # 调度配置（Schedule 层）
    │   │   └── *.py            # 各任务的调度配置构建器
    │   ├── services/           # 业务逻辑（Service 层）
    │   │   ├── node_topology_service.py       # 拓扑任务运行时装配
    │   │   ├── node_topology_fetch_service.py # 拓扑数据抓取
    │   │   ├── node_topology_parse_service.py # 拓扑数据解析
    │   │   ├── node_topology_worker.py        # 拓扑 Worker（并发消费队列）
    │   │   └── node_topology_graph_sync_service.py # 图同步服务
    │   ├── repositories/       # 数据访问（Repository 层）
    │   │   ├── node_topology_repository.py    # 拓扑数据持久化
    │   │   └── node_list_snapshot_repository.py # 快照数据持久化
    │   ├── source/             # 数据源客户端与解析器
    │   │   ├── client.py       # AllStarLink API 客户端
    │   │   └── mapper.py       # 数据解析器
    │   └── models/             # 领域模型与记录对象
    │       ├── domain.py       # 领域模型（运行时状态）
    │       └── record.py       # 记录对象（数据传输对象）
    │
    ├── aredn/                  # AREDN 数据源（结构同上）
    │   ├── module.py
    │   ├── jobs/
    │   │   └── online_snapshot_job.py         # 在线快照任务（整点执行）
    │   ├── schedules/
    │   ├── services/
    │   ├── repositories/
    │   ├── source/
    │   └── models/
    │
    └── brandmeister/           # BrandMeister 数据源（结构同上）
        ├── module.py
        ├── jobs/
        │   ├── device_master_job.py           # 设备-Master 任务
        │   ├── cluster_job.py                 # Cluster 任务
        │   ├── talkgroup_job.py               # TalkGroup 任务
        │   └── _base.py                       # BM 任务基类
        ├── schedules/
        ├── services/
        ├── repositories/
        ├── source/
        └── models/
```

## 架构设计

### 1. 模块化数据源架构

每个数据源（AllStarLink/AREDN/BrandMeister）是一个独立模块，实现 `SourceModule` 接口：

```python
class SourceModule(Protocol):
    def register_jobs(self, context: AppContext) -> list[ScheduledJob]:
        """返回该模块的所有任务"""
```

**职责分层：**
- **Job 层** — 任务入口，负责调度逻辑和状态管理
- **Schedule 层** — 调度配置构建器，从 Settings 读取配置
- **Service 层** — 业务逻辑，协调 Repository 和 Source
- **Repository 层** — 数据访问，封装 MySQL/Neo4j 写入
- **Source 层** — 数据源客户端与解析器，封装 HTTP 请求和数据解析
- **Models 层** — 领域模型（运行时状态）和记录对象（数据传输对象）

### 2. 统一调度器

`AppScheduler` 支持三种任务模式：

1. **continuous** — 常驻运行，适合持续消费队列的任务（如 AllStarLink node_topology）
2. **interval** — 定时执行，适合周期性快照任务（如 AREDN online_snapshot）
3. **manual** — 手动触发，不参与自动调度（预留补数入口）

调度器特性：
- 自动重试：任务失败后进入冷却期，达到连续失败阈值后延长冷却时间
- 状态跟踪：记录每个任务的运行状态、最后成功/失败时间、连续失败次数
- 优雅关闭：收到 SIGINT/SIGTERM 信号后取消所有任务并关闭资源

### 3. 批次管理

`BatchManager` 按小时生成全局批次号（格式：`YYYYMMDDHH`），用于：
- 标识一轮数据采集
- ODS 表的分区键
- 图数据的时态标记

批次号存储在 Redis，跨模块共享，确保同一小时内所有数据源使用相同批次号。

### 4. 任务队列

`RedisPriorityQueue` 基于 Redis ZSET 实现优先级队列：
- 按数据源隔离（`{source_name}:task_queue`）
- 支持优先级（高优先级任务先出队）
- 去重（使用 Redis SET 记录已入队节点）
- 批量锁（避免并发批量入队冲突）

### 5. 限流器

`RateLimiter` 实现令牌桶算法：
- 控制请求速率（如 20 req/min）
- 支持多个限流器实例（按数据源隔离）
- 异步等待令牌

### 6. 地理位置增强

`GeoEnricher` 使用 Redis 缓存地理位置查询结果：
- 输入：callsign 或 node_id
- 输出：经纬度、城市、国家
- 缓存 TTL：7 天

## 数据源爬虫策略

### AllStarLink

**数据源特点：**
- 节点拓扑实时变化
- 需要先获取在线节点列表，再逐个查询节点详情
- 节点详情包含连接关系（links）

**爬虫策略：**

1. **node_topology** (continuous)
   - 启动 3 个并发 Worker 消费节点详情队列
   - 共享限流器（20 req/min）和请求协调器（最多 3 个并发请求）
   - 写入 ODS 表（`ods_asl_node_detail`）和 DIM 表（`dim_asl_node_detail`）
   - 可选同步到 Neo4j（节点 + 关系）

2. **node_list_snapshot** (continuous)
   - 每小时抓取在线节点列表
   - 将节点 ID 批量入队到优先级队列
   - 写入 ODS 表（`ods_asl_node_online_list`）

3. **node_online_count** (continuous)
   - 每小时抓取在线节点总数
   - 写入 ODS 表（`ods_asl_node_online_count`）

4. **node_detail_backfill** (continuous)
   - 补全过期节点详情（超过 24 小时未更新）
   - 从 DIM 表查询过期节点，入队到优先级队列

**限流参数：**
- 速率限制：20 req/min
- 请求延迟：3.0-3.5 秒
- 429 冷却：30 秒

### AREDN

**数据源特点：**
- 提供聚合 JSON 文件（包含所有在线节点）
- 数据更新频率低（每小时）
- 单次请求获取全量数据

**爬虫策略：**

1. **online_snapshot** (interval, 3600s)
   - 每小时整点执行
   - 抓取聚合 JSON 文件（~10MB）
   - 解析节点和链路关系
   - 写入 ODS 表（`ods_aredn_node_all_1h`）和 DIM 表（`dim_aredn_node`）
   - 可选同步到 Neo4j

**限流参数：**
- 请求超时：600 秒（文件较大）

**分布式锁：**
- 使用 Redis 锁避免并发执行（TTL = 2 * interval）
- 启动时检测未完成批次，自动恢复

### BrandMeister

**数据源特点：**
- 三类对象：Device、Cluster、TalkGroup
- TalkGroup 需要先获取列表，再逐个查询设备列表
- 数据量大（TalkGroup 数千个，每个 TG 可能有数百个设备）

**爬虫策略：**

1. **device_master** (interval, 3600s)
   - 抓取所有设备和 Master 信息
   - 写入 ODS 表（`ods_bm_device_all_1h`, `ods_bm_master_all_1h`）
   - 写入 DIM 表（`dim_bm_device`, `dim_bm_master`）
   - 可选同步到 Neo4j（节点 + `BM_DEVICE_ON_MASTER` 关系）

2. **cluster** (interval, 3600s)
   - 抓取所有 Cluster 信息
   - 写入 ODS 表（`ods_bm_cluster_all_1h`）和 DIM 表（`dim_bm_cluster`）
   - 可选同步到 Neo4j（节点 + `BM_CLUSTER_ON_MASTER` 关系）

3. **talkgroup** (interval, 3600s)
   - 先抓取 TalkGroup 列表
   - 批量查询每个 TG 的设备列表（batch_size=20）
   - 写入 ODS 表（`ods_bm_talkgroup_all_1h`）和 DIM 表（`dim_bm_talkgroup`）
   - 可选同步到 Neo4j（节点 + `BM_DEVICE_ACTIVE_ON_TG` 关系）

**限流参数：**
- 速率限制：60 req/min（全局）
- 请求超时：300 秒

**时态关系策略：**
- Neo4j 关系采用"时态边"模型
- 活跃关系：`end_time = null`
- 失效关系：设置 `end_time`（不删除）
- 详见 `doc/数据源拓扑存储策略/README_BM_TOPOLOGY_STORAGE_STRATEGY.md`

## 数据存储策略

### MySQL（爬虫写入层）

**ODS 层（操作数据存储）：**
- 保留每个批次的历史快照
- 唯一键：`(batch_no, 业务主键)`
- 表命名：`ods_{source}_{object}_all_1h`

**DIM 层（维度表）：**
- 保留最新状态
- 唯一键：业务主键
- 使用 `INSERT ... ON DUPLICATE KEY UPDATE` 实现 UPSERT
- 表命名：`dim_{source}_{object}`

### Neo4j（图数据库，可选）

**控制开关：**
- 环境变量：`ENABLE_GRAPH_SYNC`（默认 `false`）
- `true` — 爬虫运行时同步到 Neo4j
- `false` — 跳过 Neo4j 连接与写入

**节点模型：**
- AllStarLink: `asl_node`
- AREDN: `aredn_node`
- BrandMeister: `bm_device`, `bm_master`, `bm_cluster`, `bm_talkgroup`

**关系模型：**
- AllStarLink: `ASL_LINK`
- AREDN: `AREDN_LINK`
- BrandMeister: `BM_DEVICE_ON_MASTER`, `BM_CLUSTER_ON_MASTER`, `BM_DEVICE_ACTIVE_ON_TG`

**时态关系：**
- 活跃关系：`end_time = null`
- 失效关系：设置 `end_time`（不删除旧边）
- 支持历史拓扑查询

## 配置管理

### 配置文件

`src/link_scraper/config/settings.py` 定义所有配置类，通过环境变量或代码默认值初始化。

### 关键配置

**数据库连接：**
- `NEO4J_URI`, `NEO4J_USER`, `NEO4J_PASSWORD`
- `REDIS_HOST`, `REDIS_PORT`, `REDIS_PASSWORD`, `REDIS_DB`
- `MYSQL_HOST`, `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_DATABASE`
**网络控制：**
- `RATE_LIMIT` — 全局速率限制（req/min）
- `REQUEST_DELAY_MIN`, `REQUEST_DELAY_MAX` — 请求延迟范围（秒）
- `COOLDOWN_429` — 429 响应冷却时间（秒）
- `SCRAPER_PROXY_URL`, `SCRAPER_PROXY_ENABLED` — 代理配置

**模块开关：**
- `ENABLED_MODULES` — 启用的模块列表（逗号分隔，如 `allstarlink,aredn,brandmeister`）
- `ALLSTARLINK_ENABLED`, `AREDN_ENABLED`, `BRANDMEISTER_ENABLED` — 各模块开关
- `ENABLE_GRAPH_SYNC` — Neo4j 图同步开关

**任务调度：**
- `{MODULE}_{TASK}_ENABLED` — 任务开关
- `{MODULE}_{TASK}_MODE` — 任务模式（continuous/interval/manual）
- `{MODULE}_{TASK}_INTERVAL_SECONDS` — 间隔时间（interval 模式）
- `{MODULE}_{TASK}_COOLDOWN_SECONDS` — 冷却时间
- `{MODULE}_{TASK}_MAX_CONSECUTIVE_FAILURES` — 最大连续失败次数

### 配置优先级

1. 环境变量（最高优先级）
2. 代码默认值（`settings.py` 中的 `os.getenv` 默认值）

## 编码规范

### 通用规范

1. **先方案后代码** — 重要改动前先给出实现方案，用户确认后再改动代码
2. **代码优先** — 文档与代码不一致时以代码为准
3. **职责分离** — 不要跨目录扩散实现；公共能力抽取到 `utils/`
4. **模块隔离** — 各数据源模块内部实现独立，不要相互依赖

### Python 规范

- 所有接口方法必须写 docstring 注释（描述、参数、返回值）
- 方法体内多步骤逻辑按代码段添加分点注释：`# 1. ...` `# 2. ...`
- 使用 type hints（Python 3.10+ 语法）
- 异步函数使用 `async def`，同步函数使用 `def`
- 异常处理：捕获具体异常类型，避免裸 `except`
- 日志级别：DEBUG（调试信息）、INFO（关键步骤）、WARNING（异常但可恢复）、ERROR（错误）

### 数据访问规范

- **ODS 写入** — 使用 `INSERT INTO` 追加写入
- **DIM 写入** — 使用 `INSERT ... ON DUPLICATE KEY UPDATE` 实现 UPSERT
- **Neo4j 写入** — 使用 `MERGE` 创建节点，`MATCH` + `CREATE` 创建关系
- **Redis 操作** — 使用 `redis.asyncio` 异步客户端

### 输出规范

AI 本次对话输出完后结尾加"爹我输出完了"

## 常见开发任务

### 添加新数据源

1. 在 `modules/` 下创建新目录（如 `modules/newsource/`）
2. 实现 `SourceModule` 接口（`module.py`）
3. 按分层创建 `jobs/`, `schedules/`, `services/`, `repositories/`, `source/`, `models/`
4. 在 `config/settings.py` 添加配置类
5. 在 `app/bootstrap.py` 的 `load_modules` 中注册模块

### 添加新任务

1. 在对应模块的 `jobs/` 下创建 Job 类
2. 在 `schedules/` 下创建调度配置构建器
3. 在 `services/` 下实现业务逻辑
4. 在 `repositories/` 下实现数据访问
5. 在模块的 `module.py` 中注册 Job

### 调试单个任务

1. 修改 `config/settings.py` 中的任务开关（`{MODULE}_{TASK}_ENABLED`）
2. 设置 `LOG_LEVEL=DEBUG`
3. 运行 `python src/link_scraper/main.py`

### 修改限流参数

**方式 1：命令行参数**
```bash
python src/link_scraper/main.py <rate_limit> <delay_max> <delay_min> <cooldown>
```

**方式 2：环境变量**
```bash
export ALLSTARLINK_RATE_LIMIT=20
export ALLSTARLINK_REQUEST_DELAY_MIN=3.0
export ALLSTARLINK_REQUEST_DELAY_MAX=3.5
python src/link_scraper/main.py
```

## 注意事项

- 配置文件包含基础设施连接地址，注意勿泄露
- Neo4j 图同步默认关闭（`ENABLE_GRAPH_SYNC=false`），需要时手动开启
- AllStarLink 限流较严格（20 req/min），避免触发 429
- AREDN 聚合文件较大（~10MB），请求超时设置为 600 秒
- BrandMeister TalkGroup 数量多，批量查询时注意限流
- Redis 队列和状态缓存有 TTL，长时间停机后可能丢失状态
- 批次号按小时生成，跨小时时会自动切换批次
- 调度器会自动重试失败任务，连续失败达到阈值后延长冷却时间
