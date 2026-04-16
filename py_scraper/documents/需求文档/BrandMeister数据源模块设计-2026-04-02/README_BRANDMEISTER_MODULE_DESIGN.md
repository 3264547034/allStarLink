# BrandMeister 数据源模块设计方案

本文档用于指导 BrandMeister 数据源模块在 `py_scraper` 中的落地实现，覆盖流程、数据结构设计、Neo4j 建模、Redis key 设计和任务调度方案。

## 1. 设计目标

BrandMeister 模块遵循以下原则：

1. 模块化接入，复用当前项目 `module -> jobs -> schedules -> services -> repositories -> source -> models -> mappers` 结构
2. MySQL ODS 保留小时级快照历史
3. MySQL DIM 保存最新态
4. Neo4j 节点保存最新态，关系保存时态历史
5. Redis 负责任务互斥、批次状态和队列调度
6. 失败后允许新批次继续执行，同时保留旧批次补偿能力

## 2. 模块目录结构

建议新增：

```text
src/link_scraper/modules/brandmeister/
  module.py

  jobs/
    device_master_job.py
    cluster_job.py
    talkgroup_job.py
    __init__.py

  schedules/
    device_master_schedule.py
    cluster_schedule.py
    talkgroup_schedule.py
    __init__.py

  services/
    brandmeister_device_master_service.py
    brandmeister_cluster_service.py
    brandmeister_talkgroup_service.py
    brandmeister_batch_state_service.py
    __init__.py

  repositories/
    brandmeister_mysql_repository.py
    brandmeister_graph_repository.py
    brandmeister_redis_repository.py
    __init__.py

  source/
    realtime_client.py
    rest_client.py
    parser.py
    mapper.py
    __init__.py

  models/
    payload/
      brandmeister_realtime_payload.py
      brandmeister_rest_payload.py
      __init__.py
    domain/
      brandmeister_device_snapshot.py
      brandmeister_master_snapshot.py
      brandmeister_cluster_snapshot.py
      brandmeister_talkgroup_snapshot.py
      brandmeister_relation_snapshot.py
      brandmeister_batch_state.py
      __init__.py
    record/
      __init__.py

  mappers/
    __init__.py

  utils/
    country_resolver.py
    batch_no.py
    status_mapper.py
    __init__.py

  __init__.py
```

## 3. 数据抓取流程

## 3.1 总体流程

BrandMeister 每小时整点运行三个任务：

1. 设备与服务器任务
2. 集群任务
3. TalkGroup 任务

建议流程：

```text
整点触发
-> 创建 batch_no
-> 三个任务并发启动

任务1：device_master
-> 抓 infoService 在线设备
-> 抓 master 列表
-> 遍历 master 抓 device/byMaster/{id}
-> 设备详情补全 + 地理增强
-> 写 MySQL ODS/DIM
-> 写 Neo4j 节点 + DEVICE_ON_MASTER

任务2：cluster
-> 抓 cluster 列表
-> cluster 国家识别
-> 写 MySQL ODS/DIM
-> 写 Neo4j 节点 + CLUSTER_ON_MASTER
-> 如后续确认成员接口，再补 DEVICE_IN_CLUSTER

任务3：talkgroup
-> 抓 talkgroup 列表
-> talkgroup 国家识别
-> 遍历 TG 抓 talkgroup/{id}/devices
-> 写 MySQL ODS/DIM
-> 写 Neo4j 节点 + DEVICE_ACTIVE_ON_TG
```

## 3.2 设备与服务器任务

职责：

1. 调用 `infoService`
2. 获取 `repeater / hotspot / terminal` 在线列表
3. 调用 `/v2/master`
4. 遍历 master 调用 `/v2/device/byMaster/{id}`
5. 用 `byMaster` 结果补全设备详情
6. 对有坐标的设备做国家 / 大洲 / 城市增强
7. 写入：
   - `ods_bm_device_all_1h`
   - `ods_bm_master_all_1h`
   - `ods_bm_device_online_count_all_1h`
   - `dim_bm_device`
   - `dim_bm_master`
8. 更新 Neo4j：
   - `bm_device`
   - `bm_master`
   - `BM_DEVICE_ON_MASTER`

## 3.3 集群任务

职责：

1. 调用 `/v2/cluster`
2. 对 cluster 做国家解析
3. 统计集群连接数量
4. 写入：
   - `ods_bm_cluster_all_1h`
   - `dim_bm_cluster`
5. 更新 Neo4j：
   - `bm_cluster`
   - `BM_CLUSTER_ON_MASTER`

说明：

1. `cluster` 页面国家不是接口直接返回
2. 需要用 `cluster_id` 前缀规则解析

## 3.4 TalkGroup 任务

职责：

1. 调用 `/v2/talkgroup`
2. 对 talkgroup 做国家解析
3. 遍历 talkgroup 调用 `/v2/talkgroup/{id}/devices`
4. 统计连接数量
5. 写入：
   - `ods_bm_talkgroup_all_1h`
   - `dim_bm_talkgroup`
6. 更新 Neo4j：
   - `bm_talkgroup`
   - `BM_DEVICE_ACTIVE_ON_TG`

说明：

1. TalkGroup 国家不是接口直接返回
2. 需要按前端规则解析

## 4. 数据结构设计

## 4.1 MySQL ODS 设计原则

ODS 采用小时级全量快照：

1. 保留 `batch_no`
2. 保留 `snapshot_time`
3. 同一批次同一业务主键只保留一条记录

## 4.2 MySQL DIM 设计原则

DIM 保存资源最新态：

1. 使用业务唯一键 upsert
2. 不按批次追加
3. `batch_no` 仅记录最近一次更新来源

## 4.3 Neo4j 节点设计

节点只保留最新态，不按批次建新点。

### 4.3.1 bm_device

唯一键：

1. `device_type + node_id`

建议属性：

1. `node_id`
2. `device_type`
3. `callsign`
4. `hardware`
5. `firmware`
6. `terminal_type`
7. `agent`
8. `tx`
9. `rx`
10. `colorcode`
11. `status_code`
12. `status_text`
13. `master_id`
14. `country`
15. `continent`
16. `city`
17. `lat`
18. `lon`
19. `website`
20. `pep`
21. `agl`
22. `priority_description`
23. `description`
24. `extra`
25. `last_batch_no`
26. `create_time`
27. `update_time`

### 4.3.2 bm_talkgroup

唯一键：

1. `tg_id`

建议属性：

1. `tg_id`
2. `name`
3. `country`
4. `connections`
5. `last_batch_no`
6. `create_time`
7. `update_time`

### 4.3.3 bm_master

唯一键：

1. `master_id`

建议属性：

1. `master_id`
2. `country`
3. `address`
4. `connections`
5. `last_batch_no`
6. `create_time`
7. `update_time`

### 4.3.4 bm_cluster

唯一键：

1. `cluster_id`

建议属性：

1. `cluster_id`
2. `name`
3. `country`
4. `master_id`
5. `talkgroup`
6. `repeaters_only`
7. `connections`
8. `last_batch_no`
9. `create_time`
10. `update_time`

## 4.4 Neo4j 关系设计

### 4.4.1 关系属性

所有时态边统一保留：

1. `start_time`
2. `end_time`
3. `batch_no`
4. `source`
5. `create_time`
6. `update_time`

### 4.4.2 BM_DEVICE_ON_MASTER

含义：

1. 描述设备在哪个 master 下挂载

来源：

1. `/v2/device/byMaster/{id}`

更新策略：

1. 新批次仍存在则保持未结束
2. 新批次消失则补 `end_time`

### 4.4.3 BM_CLUSTER_ON_MASTER

含义：

1. 描述 cluster 属于哪个 master

来源：

1. `/v2/cluster`

更新策略：

1. 默认视为稳定关系
2. 仍保留时态字段，防止未来发生迁移

### 4.4.4 BM_DEVICE_ACTIVE_ON_TG

含义：

1. 描述设备在当前批次是否处于某个 talkgroup 连接关系中

来源：

1. `/v2/talkgroup/{id}/devices`

更新策略：

1. 当前批次命中则保持有效
2. 当前批次未命中则结束旧边

### 4.4.5 BM_DEVICE_IN_CLUSTER

说明：

1. 本期不作为强制落地关系
2. 需要等 `cluster/{id}/members` 结构稳定后再纳入

## 5. 国家解析规则设计

## 5.1 Cluster 国家解析

前端规则：

1. 取 `cluster_id` 前三位
2. 按前缀映射国家代码
3. 特殊规则按前端函数保持兼容

## 5.2 TalkGroup 国家解析

前端规则：

1. TG 首位为 `9`
   - 视为 `Global`
2. TG 等于 `4000`
   - 国家为空
3. TG 前四位为 `2440`
   - 特判为 `AX`
4. 否则取前三位映射国家代码

## 5.3 Device 国家解析

建议优先级：

1. 接口原始地理字段
2. 地理增强结果
3. 必要时再考虑规则回退

## 6. Redis Key 设计

## 6.1 设计原则

Redis key 必须按 `batch_no` 隔离，避免当前批次覆盖上一个批次未完成任务。

## 6.2 任务状态 key

1. `bm:task:status:device_master:{batch_no}`
2. `bm:task:status:cluster:{batch_no}`
3. `bm:task:status:talkgroup:{batch_no}`

状态建议：

1. `PENDING`
2. `RUNNING`
3. `PARTIAL_SUCCESS`
4. `SUCCESS`
5. `FAILED`

## 6.3 任务队列 key

1. `bm:queue:device_master:{batch_no}`
2. `bm:queue:cluster:{batch_no}`
3. `bm:queue:talkgroup:{batch_no}`

## 6.4 重试队列 key

1. `bm:retry:device_master:{batch_no}`
2. `bm:retry:cluster:{batch_no}`
3. `bm:retry:talkgroup:{batch_no}`

## 6.5 批次元信息 key

1. `bm:batch:meta:{batch_no}`

建议字段：

1. `batch_no`
2. `scheduled_at`
3. `status`
4. `expected_count`
5. `done_count`
6. `failed_count`
7. `last_error`

## 6.6 运行锁 key

建议每个任务一个运行锁：

1. `bm:lock:device_master`
2. `bm:lock:cluster`
3. `bm:lock:talkgroup`

## 7. 任务调度设计

## 7.1 任务模型

使用三个独立 job：

1. `brandmeister.device_master`
2. `brandmeister.cluster`
3. `brandmeister.talkgroup`

## 7.2 调度模式

建议：

1. 每小时整点调度
2. 同一任务不允许并发重复执行
3. 不同任务之间允许并发

## 7.3 主 worker / 补偿 worker 模式

### 主 worker

职责：

1. 处理当前小时批次

### 补偿 worker

职责：

1. 处理历史未完成批次

执行规则：

1. 新批次开始时，若上一批次仍有未完成任务，不覆盖旧队列
2. 旧批次转入补偿 worker 消费
3. 当前批次由主 worker 消费

## 8. 关系边更新策略

以 `BM_DEVICE_ACTIVE_ON_TG` 为例：

1. 当前批次命中某条关系
   - 若不存在未结束边，则新建边
   - 若已存在未结束边，则不重复新增
2. 当前批次未命中某条旧关系
   - 若旧边 `end_time IS NULL`，则更新 `end_time = 当前批次时间减一小时`

其它时态边同理。

## 9. MySQL 与 Neo4j 协作方案

### 9.1 MySQL

职责：

1. 保存每小时 ODS 快照
2. 保存 DIM 最新态
3. 支撑在线数量统计和历史时刻在线查询

### 9.2 Neo4j

职责：

1. 保存最新节点属性
2. 保存历史时态关系
3. 支撑某一时刻拓扑关系查询

### 9.3 地图时刻回放

查询思路：

1. 先查 MySQL ODS，得到某时刻在线设备
2. 再查 Neo4j，过滤该时刻有效的关系边
3. 合并输出为地图拓扑

## 10. 风险与约束

1. `infoService` 不在官方 Swagger 文档内，需自行维护兼容性
2. `talkgroup/{id}/devices` 量大，需考虑分页、分批和队列消费
3. `cluster/{id}/members` 当前语义仍需继续验证
4. `status_text` 不能完全依赖在线实时接口，建议统一做标准化映射
5. Redis 队列和状态必须按批次隔离，否则仍会出现上一小时任务被覆盖的问题

## 11. 结论

BrandMeister 模块最合适的落地方式是：

1. MySQL 保留小时级 ODS 快照
2. MySQL DIM 保存最新态
3. Neo4j 节点保存最新态
4. Neo4j 关系保存时态历史
5. Redis 按 `batch_no` 管理任务队列和状态
6. 通过主 worker + 补偿 worker 解决跨小时遗留任务问题
