# BrandMeister 数据源模块任务清单

本文档用于指导 BrandMeister 模块的具体开发落地，按模块拆分实施任务。

## 1. 目录与模块接入

需要完成：

1. 新建 `src/link_scraper/modules/brandmeister/`
2. 新建 `jobs/`
3. 新建 `schedules/`
4. 新建 `services/`
5. 新建 `repositories/`
6. 新建 `source/`
7. 新建 `models/payload/`
8. 新建 `models/domain/`
9. 新建 `models/record/`
10. 新建 `mappers/`
11. 新建 `utils/`
12. 在 `bootstrap` 中注册 `brandmeister` 模块

## 2. 配置实现

需要完成：

1. 在 `config/settings.py` 中新增 `BrandmeisterSourceConfig`
2. 在 `config/settings.py` 中新增 `BrandmeisterTaskConfig`
3. 在 `config/settings.py` 中新增 `BrandmeisterRedisConfig`
4. 在 `Settings` 中挂载 `settings.brandmeister`

建议环境变量：

1. `BRANDMEISTER_ENABLED`
2. `BRANDMEISTER_REALTIME_URL`
3. `BRANDMEISTER_API_BASE_URL`
4. `BRANDMEISTER_DEVICE_MASTER_ENABLED`
5. `BRANDMEISTER_CLUSTER_ENABLED`
6. `BRANDMEISTER_TALKGROUP_ENABLED`
7. `BRANDMEISTER_TASK_TIMEOUT_SECONDS`
8. `BRANDMEISTER_TASK_COOLDOWN_SECONDS`

## 3. Source 层实现

### 3.1 实时客户端

需要完成：

1. 实现 `infoService` 握手
2. 实现 `getList`
3. 实现 `getTerminal`
4. 输出 `repeater / hotspot / terminal` 原始 payload

### 3.2 REST 客户端

需要完成：

1. 请求 `/v2/master`
2. 请求 `/v2/device/byMaster/{id}`
3. 请求 `/v2/cluster`
4. 请求 `/v2/cluster/{id}/members`
5. 请求 `/v2/talkgroup`
6. 请求 `/v2/talkgroup/{id}/devices`
7. 请求 `/v2/device/{id}`
8. 请求 `/v2/device/{id}/profile`

### 3.3 Parser / Mapper

需要完成：

1. 在线三类设备归一化
2. Master 数据归一化
3. Cluster 数据归一化
4. TalkGroup 数据归一化
5. 时态边快照归一化

## 4. 工具实现

### 4.1 国家解析器

需要完成：

1. `cluster_id -> country` 规则解析
2. `talkgroup_id -> country` 规则解析
3. Global TG 识别
4. 特殊号段识别

### 4.2 状态映射器

需要完成：

1. `status_code -> status_text` 统一映射
2. 兼容 realtime 和 REST 两套文案
3. 输出标准化状态值

### 4.3 batch_no 工具

需要完成：

1. 生成整点批次号
2. 计算前一小时批次号
3. 将批次号转换为 datetime

## 5. MySQL Repository 实现

需要完成：

1. 写入 `ods_bm_device_all_1h`
2. 写入 `ods_bm_master_all_1h`
3. 写入 `ods_bm_cluster_all_1h`
4. 写入 `ods_bm_talkgroup_all_1h`
5. 写入 `ods_bm_device_online_count_all_1h`
6. upsert `dim_bm_device`
7. upsert `dim_bm_master`
8. upsert `dim_bm_cluster`
9. upsert `dim_bm_talkgroup`

需要补充：

1. 同批次唯一键控制
2. ODS 与 DIM 局部事务
3. 批量写入能力

## 6. Neo4j Repository 实现

需要完成：

1. `MERGE` `bm_device`
2. `MERGE` `bm_master`
3. `MERGE` `bm_cluster`
4. `MERGE` `bm_talkgroup`
5. 写入 `BM_DEVICE_ON_MASTER`
6. 写入 `BM_CLUSTER_ON_MASTER`
7. 写入 `BM_DEVICE_ACTIVE_ON_TG`

需要实现的时态逻辑：

1. 若无未结束边则创建
2. 若已有未结束边则不重复新增
3. 若本批次缺失旧关系则补 `end_time`

## 7. Redis Repository 实现

需要完成：

1. 运行锁读写
2. 批次状态读写
3. 任务队列入队 / 出队
4. 重试队列入队 / 出队
5. 批次元信息更新

需要实现的 key：

1. `bm:lock:device_master`
2. `bm:lock:cluster`
3. `bm:lock:talkgroup`
4. `bm:task:status:device_master:{batch_no}`
5. `bm:task:status:cluster:{batch_no}`
6. `bm:task:status:talkgroup:{batch_no}`
7. `bm:queue:device_master:{batch_no}`
8. `bm:queue:cluster:{batch_no}`
9. `bm:queue:talkgroup:{batch_no}`
10. `bm:retry:device_master:{batch_no}`
11. `bm:retry:cluster:{batch_no}`
12. `bm:retry:talkgroup:{batch_no}`
13. `bm:batch:meta:{batch_no}`

## 8. Service 实现

### 8.1 device_master_service

需要完成：

1. 抓三类在线设备
2. 统计在线数量
3. 抓 master 列表
4. 遍历 master 抓 `device/byMaster`
5. 用 byMaster 详情补全在线设备
6. 做地理增强
7. 写 MySQL
8. 写 Neo4j
9. 更新 Redis 状态

### 8.2 cluster_service

需要完成：

1. 抓 cluster 列表
2. 做国家解析
3. 统计连接数
4. 写 MySQL
5. 写 Neo4j
6. 更新 Redis 状态

### 8.3 talkgroup_service

需要完成：

1. 抓 talkgroup 列表
2. 做国家解析
3. 将待抓取 TG 放入队列
4. 消费 TG 队列抓 `talkgroup/{id}/devices`
5. 聚合连接数
6. 写 MySQL
7. 写 Neo4j
8. 更新 Redis 状态

## 9. Job 与 Schedule 实现

需要完成：

1. `brandmeister.device_master` job
2. `brandmeister.cluster` job
3. `brandmeister.talkgroup` job
4. 三个 schedule
5. 整点触发逻辑
6. 锁控制逻辑

## 10. 主 worker / 补偿 worker

需要完成：

1. 主 worker 只消费当前批次
2. 补偿 worker 只消费历史未完成批次
3. 当前批次开始前检查上批次遗留任务
4. 遗留任务转入补偿消费范围
5. 当前批次完成后清理对应队列 key

## 11. 测试清单

需要补充测试：

1. `infoService` 握手测试
2. `getList` 解析测试
3. `getTerminal` 解析测试
4. `master` 列表解析测试
5. `device/byMaster` 解析测试
6. `cluster` 国家解析测试
7. `talkgroup` 国家解析测试
8. `status_code -> status_text` 映射测试
9. ODS 批量写入测试
10. DIM upsert 测试
11. Neo4j 节点 `MERGE` 测试
12. Neo4j 时态边更新测试
13. Redis 队列状态测试
14. 上批次遗留任务补偿测试

## 12. 实施顺序建议

推荐顺序：

1. 建表 DDL 落地
2. 配置接入
3. Source client 实现
4. 国家解析器与状态映射器
5. Domain / Record / Mapper
6. MySQL Repository
7. Neo4j Repository
8. Redis Repository
9. 三个 Service
10. Job / Schedule
11. 主 worker / 补偿 worker
12. 测试
13. 文档补充

## 13. 里程碑建议

### 里程碑 1

完成：

1. MySQL ODS / DIM
2. 设备与服务器任务
3. `BM_DEVICE_ON_MASTER`

### 里程碑 2

完成：

1. 集群任务
2. `BM_CLUSTER_ON_MASTER`

### 里程碑 3

完成：

1. TalkGroup 任务
2. `BM_DEVICE_ACTIVE_ON_TG`
3. Redis 补偿 worker

### 里程碑 4

完成：

1. `cluster members` 进一步验证
2. `BM_DEVICE_IN_CLUSTER` 是否正式接入

## 14. 完成标准

完成标准：

1. 每小时整点可以稳定运行
2. 三类任务可并发执行
3. ODS 可以保留小时快照历史
4. DIM 可以保存最新态
5. Neo4j 节点不重复
6. Neo4j 时态边可正确开闭
7. Redis 不再出现跨小时队列覆盖问题
8. 可支撑后续某一时刻在线拓扑查询
