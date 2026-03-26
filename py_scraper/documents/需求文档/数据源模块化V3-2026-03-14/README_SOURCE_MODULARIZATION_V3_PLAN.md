# 数据源模块化 V3 重构结果

本文档同步 `py_scraper` 当前已经落地的 V3 重构结果，重点说明最终结构、边界划分和当前完成状态。

## 1. 重构目标

本轮重构遵循以下原则：

1. 简单设计，不为分层而分层
2. 低耦合、高内聚
3. 全局只保留最薄运行框架
4. 各 source 相关逻辑尽量收进自己的模块
5. 支持后续继续接入新的 link 数据源

## 2. 当前目录结构

```text
src/link_scraper/
├── app/
│   ├── bootstrap.py
│   ├── container.py
│   ├── context.py
│   ├── contracts.py
│   ├── scheduler.py
│   └── task_registry.py
├── config/
│   └── settings.py
├── database/
│   ├── base.py
│   ├── mysql_manager.py
│   └── neo4j_manager.py
├── modules/
│   ├── allstarlink/
│   │   ├── jobs/
│   │   ├── schedules/
│   │   ├── services/
│   │   ├── repositories/
│   │   ├── source/
│   │   ├── models/
│   │   │   ├── payload/
│   │   │   ├── domain/
│   │   │   └── record/
│   │   ├── mappers/
│   │   └── module.py
│   └── aredn/
│       ├── jobs/
│       ├── schedules/
│       ├── services/
│       ├── repositories/
│       ├── source/
│       ├── models/
│       │   ├── payload/
│       │   ├── domain/
│       │   └── record/
│       ├── mappers/
│       └── module.py
├── sources/
│   └── __init__.py
└── main.py
```

## 3. 边界划分

### 3.1 全局层

全局目录只保留真正共享的框架能力：

1. `app/`
   负责启动、装配、调度
2. `config/`
   负责共享运行配置
3. `database/`
   只负责数据库连接与基础执行
4. `sources/__init__.py`
   只保留 source 协议和统一装配入口
5. `utils/`
   保留共享工具，如 `batch_manager`、`rate_limiter`

### 3.2 数据源模块

`modules/allstarlink/` 和 `modules/aredn/` 分别负责各自 source 的业务闭环：

1. source URL 和响应解析
2. payload / domain / record 模型
3. 爬虫抓取与解析逻辑
4. MySQL / Neo4j 业务写入逻辑
5. 任务调度定义

## 4. 当前爬虫链路

### 4.1 `allstarlink.node_topology` 主链

这是当前生产主链，流程如下：

1. `scanner` 抓取在线节点列表
2. 将列表转换成队列可消费数据
3. 批量更新 MySQL `dim_nodes` 的在线状态
4. 将需要深度抓取的节点写入 Redis 队列
5. `worker` 逐个消费节点详情
6. 解析成领域模型
7. 写入 Neo4j 图数据
8. 写入 MySQL 维表与 ODS 明细

### 4.2 `allstarlink.node_list_snapshot` 轻量任务

该任务仍然保留，但职责已收窄为：

1. 定时抓取在线节点列表
2. 生成节点数量摘要
3. 只写 Redis 最新摘要
4. 摘要包含当前 `batch_no` 和 `status`
5. 当 `node_topology` 当前批次队列清空时，摘要状态更新为 `success`

说明：

- 已移除 `ods_node_list_snapshots` 相关 MySQL 落库逻辑
- 不再依赖不存在的历史快照表

### 4.3 `aredn.online_snapshot` 批次快照链路

当前已落地的 AREDN 任务流程如下：

1. 任务自身常驻运行，并在 job 内部对齐整点
2. 启动快照抓取前先申请 AREDN Redis 运行锁
3. 抓取 `out.json`
4. MySQL 写入 `ods_aredn_node_online_count`
5. MySQL 追加写入 `ods_aredn_node_online_details`
6. Neo4j 写入 AREDN 节点与关系，并按批次保留历史
7. Redis 记录 `running / success / failed`

补充说明：

- AREDN 的 `timestamp` 使用本地抓取时间
- AREDN 在启动恢复时会清理 stale lock 后补跑

## 5. 已完成内容

### 5.1 运行框架

已完成：

1. `main.py` 只保留启动职责
2. `AppContext` / `ScheduledJob` / `SourceModule` 协议落地
3. `TaskRegistry` 和 `AppScheduler` 落地
4. `bootstrap` / `container` 装配链路落地
5. `enabled_modules` 已支持多模块同时加载

### 5.2 AllStarLink 模块化

已完成：

1. `allstarlink` 代码已收敛到 `modules/allstarlink`
2. `node_topology` 主链已模块化
3. `node_list_snapshot` 已模块化
4. payload / domain / record 模型已收进模块内
5. source client / parser / mapper 已收进模块内
6. repository 已直接承载 MySQL / Neo4j 业务写入

### 5.3 AREDN 模块化

已完成：

1. `aredn` 模块已接入 `modules/aredn`
2. `aredn.online_snapshot` 已模块化
3. AREDN source client / parser / mapper 已收进模块内
4. AREDN MySQL 与 Neo4j 持久化逻辑已落到模块内 repository
5. AREDN 当前已支持按批次保留 MySQL 与 Neo4j 历史

### 5.4 旧兼容层清理

已清理：

1. 旧全局 `domain/`
2. 旧全局 `repositories/`
3. 旧 `scrapers/` 主链实现
4. 旧 `services/` 主链实现
5. 旧 `sources/allstarlink`
6. 旧 `sources/other_source`
7. `sources/base.py`
8. `sources/factory.py`

### 5.5 配置收口

已完成：

1. 全局 `settings` 只保留共享运行配置
2. `allstarlink` 的 URL 已下沉到 `settings.allstarlink.source`
3. `aredn` 的 URL 与任务配置已下沉到 `settings.aredn`
4. `batch_manager` 已统一为小时级批次注册表
5. `settings.api` / `APIConfig` 已移除

## 6. 当前状态

### 6.1 已经结项的部分

可以认为已完成：

1. `allstarlink` 主体模块化重构
2. `aredn` 真实业务接入
3. 全局薄框架收口
4. 旧兼容层清理
5. 支持多模块同时运行的运行时骨架

### 6.2 未纳入本轮强制范围

当前不作为本轮阻塞项：

1. 调度并发控制
2. `priority_queue` 的多模块彻底解耦
3. 第三个真实数据源接入
4. MySQL / Neo4j 历史数据的归档策略

## 7. 当前验证结果

测试命令：

```bash
python -m unittest discover -s tests
```

当前结果：

1. `44` 个测试通过

## 8. 结论

当前项目已经从“全局混装的单源抓取脚本”重构成：

1. 全局薄框架
2. `allstarlink` 模块内闭环
3. `aredn` 模块内闭环
4. 支持多模块同时运行的运行时骨架

因此，本轮 V3 重构可以认为已经完成。
