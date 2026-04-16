# AGENTS.md

本文件用于说明 `py_scraper` 项目的当前架构、目录职责与开发规范。若文档描述与 `src/link_scraper/` 实际实现冲突，以源码为准。

## 1. 项目定位

`py_scraper` 是一个基于 Python 的链路数据采集项目，当前采用模块化运行时架构，统一调度多个数据源模块，将采集结果写入：

1. MySQL
2. Neo4j
3. Redis

当前已接入的数据源模块：

1. `allstarlink`
2. `aredn`
3. `brandmeister`

项目目标：

1. 周期性抓取公网节点和链路数据
2. 保留 ODS 原始快照
3. 维护 DIM 当前态
4. 在 Neo4j 中保存节点与关系图
5. 使用 Redis 管理批次、队列、状态与运行控制

## 2. 架构概览

当前项目采用“统一运行时 + source module”架构。

### 2.1 运行时层

运行时公共能力集中在 `src/link_scraper/` 下的这些目录：

1. `app/`
   负责应用启动、依赖装配、模块注册、任务注册和统一调度。
2. `config/`
   负责环境变量读取和运行时配置组装。
3. `database/`
   负责 MySQL / Neo4j 基础连接与执行层。
4. `task_queue/`
   提供 Redis 队列能力，当前主要服务于 AllStarLink 深抓场景。
5. `utils/`
   提供跨模块复用能力，例如 `BatchManager`、`RateLimiter`、`GeoEnricher`、日志工具等。

### 2.2 模块层

每个数据源模块都应尽量自包含，按职责拆分为：

1. `jobs/`
   面向调度器的任务入口，管理任务运行方式。
2. `schedules/`
   定义任务调度参数，统一组装为 `ScheduleSpec`。
3. `services/`
   编排业务流程，是模块内的主业务层。
4. `repositories/`
   负责 MySQL / Neo4j / Redis 持久化访问。
5. `source/`
   负责外部接口访问、响应解析、领域映射。
6. `models/`
   定义 payload、domain、record 等模型。
7. `module.py`
   模块注册入口，用于向系统暴露 jobs。

### 2.3 启动链路

当前主要启动链路如下：

1. `link_scraper.main`
2. `app.bootstrap`
3. `app.container`
4. `app.context`
5. `app.task_registry`
6. `app.scheduler`

调度模式约定：

1. `continuous`
   任务自身常驻运行，scheduler 负责拉起和异常恢复。
2. `interval`
   scheduler 按固定间隔调用 `run_once`。
3. `manual`
   注册但不自动执行。

### 2.4 数据与批次约定

1. 所有模块共享小时级 `batch_no`
2. ODS 优先保留原始快照
3. DIM 维护当前态
4. Neo4j 以批次快照方式保留图数据
5. Redis 负责批次、状态、队列、锁和补偿控制

## 3. 项目目录

项目当前目录结构如下：

```text
py_scraper/
├─ AGENTS.md
├─ CLAUDE.md
├─ requirements.txt
├─ requirements_neo4j.txt
├─ resource/
│  └─ database/
│     └─ init.sql
├─ documents/
│  ├─ 需求文档/
│  ├─ 规范文档/
│  ├─ 调研文档/
│  └─ 进度文档/
├─ tests/
│  ├─ test_v3_modules.py
│  ├─ test_services.py
│  ├─ test_repositories.py
│  └─ ...
└─ src/
   └─ link_scraper/
      ├─ app/
      ├─ config/
      ├─ database/
      ├─ modules/
      │  ├─ allstarlink/
      │  ├─ aredn/
      │  └─ brandmeister/
      ├─ sources/
      ├─ task_queue/
      └─ utils/
```

目录职责补充说明：

1. `resource/database/init.sql`
   维护 MySQL 初始化表结构。
2. `documents/`
   存放需求、规范、调研与进度文档。
3. `tests/`
   存放模块化测试、服务测试、仓储测试和回归测试。
4. `src/link_scraper/`
   是当前生产实现的唯一可信代码目录。

## 4. 开发规范

### 4.1 基本原则

1. 生产实现只看 `src/link_scraper/`
2. 文档与实现冲突时，以代码为准
3. source 特有逻辑不得泄漏到 `app/` 或 `config/`
4. 公共能力应优先沉淀到运行时公共层，而不是散落到模块中

### 4.2 模块改动规范

修改 source module 时，优先保持以下链路清晰：

1. `source/client.py` 抓原始响应
2. `source/parser.py` 转 payload
3. `source/mapper.py` 转 domain
4. `mappers/` 或 `models/record/` 转 record
5. `repositories/` 负责落库
6. `services/` 负责编排业务流程
7. `jobs/` 管理执行方式

### 4.3 数据规范

1. 优先保留 ODS 原始数据，再维护 DIM 当前态
2. 未知值优先写 `NULL`，不要随意写默认 `0`
3. 不要破坏跨模块共享小时级 `batch_no` 约定
4. 不要引入 MySQL 与 Neo4j 之间的分布式事务假设
5. 对 Redis 键设计、批次语义和队列状态变更要保持一致性

### 4.4 日志规范

1. 关键落地点必须打印中文日志
2. 任务启动、结束、状态变更、重试、失败、队列冷却、数据写入等关键路径应有日志
3. 高频消费细节可使用 `DEBUG` 级别日志，避免污染常规运行日志

### 4.5 开发流程规范

1. 先评审方案，再落地代码
2. 方案说明至少包含：改动范围、影响链路、关键决策点
3. 代码修改后应优先补齐对应测试或回归验证
4. 开发代码前必须先给出实现方案，并等待评审确认后再开始改代码

### 4.6 测试规范

1. 测试文件放在 `tests/`
2. 命名遵循 `test_{component}_{behavior}.py`
3. 外部依赖尽量 mock
4. 新增或修改逻辑后，至少验证对应的 `client / mapper / repository / service / job` 层

### 4.7 编码规范

1. 新增代码时应补充中文注释，说明关键意图、边界条件和非直观实现
2. 函数或方法内部如存在多步骤流程，应优先使用 `1.`、`2.`、`3.` 这类分点式中文注释提升可读性
3. 注释应解释“为什么这样做”或“这一段在流程中的作用”，避免无信息量注释

### 4.8 数据库查询权限

1. 允许在必要时连接 MySQL 查询数据，用于排查问题、核对状态和验证实现
2. 允许在必要时连接 Neo4j 查询数据，用于排查图数据写入、关系同步和批次快照问题
3. 允许在必要时连接 Redis 查询数据，用于排查批次、队列、状态键和运行时控制信息
4. 数据库访问默认以查询和验证为主，执行写入、删除或结构变更前仍需明确说明目的与影响

## 5. 初始化与运行

初始化步骤：

1. 准备 MySQL、Neo4j、Redis
2. 在 MySQL 中创建数据库
3. 手动执行 `resource/database/init.sql`
4. 安装依赖

示例：

```bash
pip install -r requirements_neo4j.txt
```

运行示例：

```bash
cd src
python -m link_scraper.main
```

## 6. 提交前检查

提交实现前建议至少检查：

1. 是否破坏小时级 `batch_no` 共享语义
2. 是否破坏 ODS / DIM 职责边界
3. 是否在关键节点补充了中文日志
4. 是否补充或更新了测试
5. 是否将 source 特有逻辑错误放入公共层
6. 是否引入了不必要的跨库耦合
