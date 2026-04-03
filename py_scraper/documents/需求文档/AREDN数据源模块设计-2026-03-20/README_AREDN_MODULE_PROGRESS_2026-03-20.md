# AREDN 数据源模块改造进度

本文档记录本轮 `other_source -> aredn` 的实际代码改造结果，作为阶段性进度沉淀。

## 1. 本轮目标

本轮目标是将原来的 `other_source` 骨架模块改造成可运行的 `aredn` 数据源模块，并接入当前 V3 模块化框架。

目标范围包括：

1. 新增 `aredn` source module
2. 基于 `https://worldmap.arednmesh.org/data/out.json` 实现在线快照抓取
3. 建立单任务整点执行链路
4. 写入 MySQL 在线数量表与在线详情表
5. upsert 写入 `dim_aredn_nodes_detail`
6. 同步写入 Neo4j 节点与连接关系
6. 加入 Redis 运行锁与批次状态记录

## 2. 已完成内容

### 2.1 模块替换

已完成：

1. 新增 `src/link_scraper/modules/aredn/`
2. 删除旧 `src/link_scraper/modules/other_source/`
3. `bootstrap` 已支持 `SOURCE_NAME=aredn`
4. `sources` 装配入口已支持 `aredn`

### 2.2 配置接入

已完成：

1. `config/settings.py` 新增 `ArednSourceConfig`
2. `config/settings.py` 新增 `ArednTasksConfig`
3. `config/settings.py` 新增 `ArednRuntimeConfig`
4. `Settings` 新增 `settings.aredn`

当前支持的配置项：

1. `AREDN_ENABLED`
2. `AREDN_ONLINE_JSON_URL`
3. `AREDN_ONLINE_SNAPSHOT_ENABLED`
4. `AREDN_ONLINE_SNAPSHOT_MODE`
5. `AREDN_ONLINE_SNAPSHOT_INTERVAL_SECONDS`
6. `AREDN_ONLINE_SNAPSHOT_TIMEOUT_SECONDS`
7. `AREDN_ONLINE_SNAPSHOT_COOLDOWN_SECONDS`
8. `AREDN_ONLINE_SNAPSHOT_MAX_CONSECUTIVE_FAILURES`

### 2.3 AREDN 单任务链路

已完成：

1. `aredn.online_snapshot` 任务
2. 整点对齐执行
3. Redis 运行锁
4. 批次号生成
5. 抓取 `out.json`
6. 在线节点数统计
7. 地理增强
8. MySQL 事务写入
9. AREDN DIM 当前态 upsert
10. Neo4j 图快照同步

核心文件：

1. `src/link_scraper/modules/aredn/jobs/online_snapshot_job.py`
2. `src/link_scraper/modules/aredn/services/online_snapshot_service.py`
3. `src/link_scraper/modules/aredn/repositories/online_snapshot_repository.py`
4. `src/link_scraper/modules/aredn/source/client.py`
5. `src/link_scraper/modules/aredn/source/parser.py`
6. `src/link_scraper/modules/aredn/source/mapper.py`

### 2.4 MySQL 与 Neo4j

已完成：

1. MySQL 写入 `ods_aredn_node_online_count`
2. MySQL 追加写入 `ods_aredn_node_online_details`
3. MySQL upsert 写入 `dim_aredn_nodes_detail`
4. Neo4j 写入 AREDN 节点
5. Neo4j 写入 `CONNECTED_TO` 关系

当前策略：

1. MySQL `count + ods detail + dim upsert` 走单库事务
2. `ods_aredn_node_online_details` 按批次全量追加
3. `dim_aredn_nodes_detail` 保存节点最新态
4. `ods_aredn_node_online_count.timestamp` 使用本地抓取时间
5. Neo4j 走独立幂等写并保留多批次图快照

补充说明：

1. DIM 层当前采用 `name` 作为业务唯一键做 upsert
2. `firstseen` 在 upsert 时保留更早值
3. `dtdlink_ip` 取自 `interfaces` 中 `name=br-dtdlink` 的 `ip`
4. 原始 `node_details/tunnels/meshrf/sysinfo/interfaces` JSON 在 DIM 中继续保留

### 2.5 Redis 锁与状态

已完成：

1. `aredn:online_snapshot:run_lock`
2. `aredn:online_snapshot:state`
3. `aredn:online_snapshot:current_batch`
4. `aredn:online_snapshot:last_success_batch`
5. `aredn:online_snapshot:last_failed_batch`

当前策略：

1. 同时只允许一个 AREDN 批次执行
2. 程序中断后不做断点续跑
3. 下次启动后创建新 `batch_no` 重新执行

### 2.6 基础设施补充

已完成：

1. `BatchManager` 新增通用批次号生成能力
2. `RelationalStorageManager` 新增 `execute_transaction(...)`

### 2.7 多模块同步运行重构

已完成：

1. `Settings` 新增 `enabled_modules` 配置入口
2. `bootstrap.load_modules(...)` 已支持按配置同时加载多个 source module
3. `TaskRegistry` 已支持聚合多个 module 的 jobs
4. `AppScheduler` 已支持统一调度多个 module 的任务
5. 测试已覆盖 `allstarlink + aredn` 同时加载场景

## 3. 当前实现方式

### 3.1 执行模型

当前 AREDN 任务使用：

1. `ScheduleSpec(mode="continuous")`
2. job 内部自己控制整点 sleep

说明：

这样做是为了复用现有 scheduler，同时满足“整点执行 + 自管理锁 + 自管理批次”的需求。

### 3.2 数据流

当前数据流如下：

```text
aredn.online_snapshot
-> 对齐到下一个整点
-> 申请 Redis 运行锁
-> 生成 batch_no
-> 抓取 out.json
-> 解析节点列表
-> 统计在线节点数
-> 地理增强
-> MySQL 事务写入 count + details
-> Neo4j 写入节点与关系
-> 更新 Redis 状态
-> 释放锁
```

## 4. 测试状态

已完成：

1. source factory 测试已改到 `aredn`
2. module 注册测试已改到 `aredn`
3. AREDN 快照服务测试已新增

测试命令：

```bash
python -m unittest discover -s tests
```

当前结果：

1. `44` 个测试通过

## 5. 当前限制

### 5.1 当前已支持与 AllStarLink 同时运行

当前运行时已支持多模块同步运行：

1. `ENABLED_MODULES=allstarlink,aredn` 时可同时加载两个模块
2. `bootstrap.load_modules(...)` 会按 `settings.enabled_modules` 顺序装配模块
3. `AppScheduler` 会为各模块任务分别创建调度协程

当前状态说明：

1. `AppContext` 已作为共享运行时上下文供多个模块共用
2. `BatchManager` 已提供跨模块共享的小时批次号能力
3. `priority_queue` 目前仍固定以 `allstarlink` 为命名空间初始化
4. 因此当前“多模块同步运行”已经成立，但队列基础设施仍偏向 AllStarLink 场景

### 5.2 当前图与明细均按批次保留历史

当前实现是：

1. MySQL 在线详情表按 `name + batch_no` 维度追加
2. Neo4j 节点与关系按批次保留快照
3. 查询当前快照时需要显式带上 `batch_no`

优点：

1. 可回溯每个批次的历史结果
2. MySQL 与 Neo4j 的批次语义保持一致

限制：

1. MySQL 和 Neo4j 数据量会持续增长

## 6. 后续建议

建议后续按以下顺序推进：

1. 观察 AREDN 实跑日志与数据质量
2. 如有需要，再补 AREDN 字段清洗规则
3. 继续解耦 `container` 中固定的 AllStarLink 队列初始化逻辑
4. 按数据量评估 MySQL 与 Neo4j 的归档或保留策略

## 7. 结论

本轮改造已经完成了从 `other_source` 骨架到 `aredn` 可运行模块的切换，当前状态可以概括为：

1. AREDN 已完成模块化接入
2. AREDN 已具备整点批次抓取能力
3. AREDN 已具备 MySQL 与 Neo4j 落库能力
4. AREDN 已具备 Redis 运行锁与状态记录能力
5. 当前系统已支持与 AllStarLink 的多模块同步运行

因此，本轮 AREDN 接入可以认为已经完成第一阶段交付。
