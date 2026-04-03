# BrandMeister 数据源模块进度文档

本文档记录当前 `BrandMeister` 模块在 `py_scraper` 中的实际落地进度，用于沉淀“已经实现了什么、还缺什么、当前按什么方式运行”。

## 1. 当前结论

当前 BrandMeister 模块已经完成第一阶段主链路接入，具备：

1. 模块化接入 V3 runtime
2. 三个任务的整点执行框架
3. Redis 运行锁、任务状态、批次队列
4. MySQL ODS / DIM 持久化
5. Neo4j 节点与三类关系写入
6. Cluster / TalkGroup 的历史遗留批次补偿消费
7. 启动时基于“当前小时执行状态”决定立即执行还是等待下一小时

但当前仍有若干待补项，主要集中在：

1. `cluster/{id}/members` 还未进入正式处理链路
2. 还没有独立进程级的补偿 worker
3. `models/payload/` 与 `models/record/` 仍是占位
4. 测试覆盖仍偏基础，缺少更完整的 source / graph / recovery 测试

## 2. 已实现内容

### 2.1 模块接入

已完成：

1. 新增 `src/link_scraper/modules/brandmeister/`
2. 模块目录下已具备 `jobs/`、`schedules/`、`services/`、`repositories/`、`source/`、`models/`、`utils/`
3. `bootstrap` 已支持 `brandmeister`
4. 多模块模式下已支持与 `allstarlink`、`aredn` 同时加载

核心入口：

1. `src/link_scraper/modules/brandmeister/module.py`
2. `src/link_scraper/app/bootstrap.py`
3. `src/link_scraper/app/task_registry.py`

### 2.2 配置接入

已完成：

1. `config/settings.py` 新增 `BrandmeisterSourceConfig`
2. `config/settings.py` 新增 `BrandmeisterTasksConfig`
3. `config/settings.py` 新增 `BrandmeisterRuntimeConfig`
4. `Settings` 已挂载 `settings.brandmeister`

当前支持的主要配置项：

1. `BRANDMEISTER_ENABLED`
2. `BRANDMEISTER_REALTIME_URL`
3. `BRANDMEISTER_API_BASE_URL`
4. `BRANDMEISTER_REQUEST_TIMEOUT_SECONDS`
5. `BRANDMEISTER_TALKGROUP_BATCH_SIZE`
6. `BRANDMEISTER_DEVICE_MASTER_ENABLED`
7. `BRANDMEISTER_CLUSTER_ENABLED`
8. `BRANDMEISTER_TALKGROUP_ENABLED`
9. `BRANDMEISTER_DEVICE_MASTER_INTERVAL_SECONDS`
10. `BRANDMEISTER_CLUSTER_INTERVAL_SECONDS`
11. `BRANDMEISTER_TALKGROUP_INTERVAL_SECONDS`

### 2.3 Source 层

已完成的 realtime 接入：

1. `infoService` 握手
2. `getList`
3. `getTerminal`
4. `repeater / hotspot / terminal` 原始 payload 获取

已完成的 REST 接入：

1. `/v2/master`
2. `/v2/device/byMaster/{id}`
3. `/v2/cluster`
4. `/v2/talkgroup`
5. `/v2/talkgroup/{id}/devices`

已完成的 parser / mapper：

1. 在线三类设备归一化
2. Master 数据归一化
3. Cluster 数据归一化
4. TalkGroup 数据归一化
5. 三类时态关系归一化

说明：

1. `device/{id}` 和 `device/{id}/profile` 已从需求文档移除，不再属于当前交付范围
2. 当前设备详情补全统一依赖 `device/byMaster`

### 2.4 三条任务链路

#### 2.4.1 `brandmeister.device_master`

已完成：

1. 整点批次执行
2. 抓取 realtime 在线设备
3. 抓取 master 列表
4. 遍历 master 调用 `device/byMaster`
5. 合并设备详情
6. 地理增强
7. MySQL ODS / DIM 写入
8. Neo4j `bm_device` / `bm_master` 节点写入
9. Neo4j `BM_DEVICE_ON_MASTER` 关系写入

#### 2.4.2 `brandmeister.cluster`

已完成：

1. 整点批次执行
2. 抓取 cluster 列表
3. 归一化 cluster 国家和连接数
4. 当前批次按 `batch_no` 写入 Redis 队列
5. 启动时优先补偿历史未完成批次
6. MySQL ODS / DIM 写入
7. Neo4j `bm_cluster` 节点写入
8. Neo4j `BM_CLUSTER_ON_MASTER` 关系写入

#### 2.4.3 `brandmeister.talkgroup`

已完成：

1. 整点批次执行
2. 抓取 talkgroup 列表
3. 当前批次 TG 按 `batch_no` 写入 Redis 队列
4. 启动时优先补偿历史未完成批次
5. 消费队列调用 `talkgroup/{id}/devices`
6. 聚合 TG 连接数
7. MySQL ODS / DIM 写入
8. Neo4j `bm_talkgroup` 节点写入
9. Neo4j `BM_DEVICE_ACTIVE_ON_TG` 关系写入
10. 按 `BRANDMEISTER_TALKGROUP_BATCH_SIZE` 批量 flush MySQL / Neo4j

### 2.5 MySQL 持久化

已完成写入：

1. `ods_bm_device_all_1h`
2. `ods_bm_master_all_1h`
3. `ods_bm_cluster_all_1h`
4. `ods_bm_talkgroup_all_1h`
5. `ods_bm_device_online_count_all_1h`
6. `dim_bm_device`
7. `dim_bm_master`
8. `dim_bm_cluster`
9. `dim_bm_talkgroup`

当前策略：

1. ODS / DIM 同一轮写入尽量放在同一个事务中
2. 同类写入默认使用批量参数执行
3. BrandMeister repository 内部按固定 `BATCH_SIZE` 拆批
4. TalkGroup 处理链路在 service 层先按 `talkgroup_batch_size` 聚合，再进入 repository 批量 upsert
5. `dim_bm_device` 每轮先统一置 `online=0`，再把当前在线设备 upsert 为在线态

### 2.6 Neo4j 持久化

已完成节点：

1. `bm_device`
2. `bm_master`
3. `bm_cluster`
4. `bm_talkgroup`

已完成关系：

1. `BM_DEVICE_ON_MASTER`
2. `BM_CLUSTER_ON_MASTER`
3. `BM_DEVICE_ACTIVE_ON_TG`

当前策略：

1. 节点 `MERGE` 后维护最新态
2. 关系按时态边处理
3. 同一关系若当前批次仍命中，则仅刷新 `batch_no/update_time`
4. 同一关系若当前批次缺失，则补 `end_time`

### 2.7 Redis 状态与补偿机制

已完成：

1. 任务运行锁
2. 任务状态写入
3. 批次元信息写入
4. 队列入队 / 出队
5. 重试队列入队 / 出队
6. 历史遗留批次列表维护

当前已使用的 key 类型：

1. `bm:lock:{task_name}`
2. `bm:task:status:{task_name}:{batch_no}`
3. `bm:queue:{task_name}:{batch_no}`
4. `bm:retry:{task_name}:{batch_no}`
5. `bm:batch:meta:{batch_no}`
6. `bm:pending_batches:{task_name}`

当前策略：

1. `device_master` 只使用运行锁和任务状态，不走队列
2. `cluster` 与 `talkgroup` 使用按 `batch_no` 隔离的队列
3. 每次启动或整点循环前先查看“当前小时 batch 状态”
4. 若当前小时状态为 `SUCCESS`，则等待到下一小时
5. 若当前小时状态为 `RUNNING`、`FAILED` 或不存在，则立即尝试继续当前小时
6. 若锁仍存在，则短暂 sleep 后重试，而不是直接跳到下一小时

## 3. 当前执行方式

### 3.1 调度模型

当前 BrandMeister 使用：

1. scheduler 层创建 3 个 job
2. job 自己在 `start()` 中控制整点睡眠与当前小时恢复判断
3. 每个 job 有独立锁和独立状态 key

### 3.2 实际数据流

当前数据流可概括为：

```text
应用启动
-> 加载 BrandMeisterModule
-> 注册 3 个 job

brandmeister.device_master
-> 判断当前小时状态
-> 获取运行锁
-> 拉 realtime 设备 + master + byMaster
-> 归一化 + 地理增强
-> MySQL 事务批量写入
-> Neo4j 节点与 BM_DEVICE_ON_MASTER
-> 更新状态并释放锁

brandmeister.cluster
-> 判断当前小时状态
-> 获取运行锁
-> 拉 cluster 列表
-> 当前批次入 Redis 队列
-> 先处理历史 pending batch
-> 再处理当前 batch
-> MySQL 事务批量写入
-> Neo4j 节点与 BM_CLUSTER_ON_MASTER
-> 更新状态、清理队列、释放锁

brandmeister.talkgroup
-> 判断当前小时状态
-> 获取运行锁
-> 拉 talkgroup 列表
-> 当前批次入 Redis 队列
-> 先处理历史 pending batch
-> 再处理当前 batch
-> 对每个 TG 拉 talkgroup/{id}/devices
-> 按 batch_size 批量 flush MySQL / Neo4j
-> 更新状态、清理队列、释放锁
```

## 4. 已知未实现项

### 4.1 数据源与业务逻辑

尚未完成：

1. `/v2/cluster/{id}/members` 还未进入正式抓取链路
2. `device -> cluster` 关系仍未接入
3. 当前 cluster 连接数仍以现有列表字段或 `members` 长度回退逻辑为主，尚未全面切到 `cluster/{id}/members`

### 4.2 worker 形态

尚未完成：

1. 当前只有“同一个 job 内先补历史再跑当前”的补偿机制
2. 还没有独立的主 worker / 补偿 worker 进程级拆分
3. 补偿能力当前只体现为 job 内部恢复，不是额外常驻 worker

### 4.3 模型与目录完整性

尚未完成：

1. `models/payload/` 仍为占位
2. `models/record/` 仍为占位
3. 目录中没有单独的 `mappers/` 子目录，当前 mapper 位于 `source/mapper.py`

### 4.4 测试覆盖

尚未完成：

1. 缺少更完整的 `infoService` 握手级单测
2. 缺少 `getList` / `getTerminal` 更细粒度解析测试
3. 缺少 Neo4j 节点 `MERGE` 和时态边开闭的专门测试
4. 缺少 Redis 恢复场景的更复杂集成测试
5. 缺少真实 source 响应样本驱动的回归测试

## 5. 当前测试状态

已完成测试：

1. module 注册测试
2. source factory 测试
3. BrandMeister 国家解析与状态映射测试
4. Redis 队列与任务状态测试
5. MySQL 事务批量写入测试
6. cluster 历史批次补偿测试
7. talkgroup 按配置分批 flush 测试
8. 当前小时启动策略测试

当前验证命令：

```bash
python -m unittest tests.test_v3_modules tests.test_brandmeister_module tests.test_source_factory
```

当前结果：

1. `37` 个测试通过

## 6. 后续建议

建议下一步按下面顺序推进：

1. 把 `cluster/{id}/members` 接进正式链路，统一 cluster 连接数口径
2. 视运行方式需要，再决定是否拆出独立补偿 worker
3. 补齐 `payload/record` 模型，收敛当前“domain 直接穿透”的实现方式
4. 增加 Neo4j 时态关系和 source 样本回归测试
5. 做一次真实环境联调，验证整点批次恢复与 Redis 状态是否符合预期

## 7. 结论

当前 BrandMeister 模块已经不是骨架状态，而是已具备可运行主链路的第一阶段实现。

可以概括为：

1. 3 个任务链路已成型
2. MySQL / Neo4j / Redis 主落点已打通
3. Cluster / TalkGroup 已具备批次隔离与历史补偿能力
4. 启动恢复策略已接入“当前小时状态驱动”逻辑
5. 仍有少量结构性缺口，但不影响当前主链路继续迭代

因此，BrandMeister 当前进度可定义为：

1. 第一阶段主流程已完成
2. 第二阶段重点应转向 `cluster members`、补偿 worker 形态和测试补强
