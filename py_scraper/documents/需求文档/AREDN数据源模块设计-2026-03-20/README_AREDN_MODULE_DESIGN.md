# AREDN 数据源模块设计方案

本文档用于指导将 `other_source` 改造成 `aredn` 数据源模块，设计目标与当前项目开发规范保持一致。

## 1. 设计目标

AREDN 模块遵循以下原则：

1. 保持轻量化，不额外引入复杂中间层
2. 继续复用当前项目的 `module -> jobs -> schedules -> services -> repositories -> source -> models -> mappers` 结构
3. 只开启一个任务
4. 以整点批次任务方式执行
5. 使用 Redis 锁避免重复执行
6. MySQL 采用局部事务
7. Neo4j 采用幂等写，不做跨存储统一事务

## 2. 数据源信息

当前唯一抓取接口：

- `aredn_online_json_url`
- `https://worldmap.arednmesh.org/data/out.json`

该接口是 AREDN 世界地图公开聚合快照，核心数据包括：

1. 节点基础标识
2. 节点位置坐标
3. 设备与固件信息
4. 射频配置
5. 系统运行信息
6. 节点接口信息
7. 邻居连接拓扑

## 3. 模块目录结构

建议将 `src/link_scraper/modules/other_source/` 替换为：

```text
src/link_scraper/modules/aredn/
  module.py

  jobs/
    online_snapshot_job.py
    __init__.py

  schedules/
    online_snapshot_schedule.py
    __init__.py

  services/
    online_snapshot_service.py
    __init__.py

  repositories/
    online_snapshot_repository.py
    __init__.py

  source/
    client.py
    parser.py
    mapper.py
    __init__.py

  models/
    payload/
      aredn_worldmap_payload.py
      __init__.py
    domain/
      aredn_node_snapshot.py
      aredn_online_count.py
      aredn_runtime_state.py
      __init__.py
    record/
      __init__.py

  mappers/
    __init__.py

  utils/
    callsign.py
    __init__.py

  __init__.py
```

## 4. 任务设计

### 4.1 唯一任务

任务名：

- `aredn.online_snapshot`

职责：

1. 抓取 `out.json`
2. 统计在线节点数
3. 写入 `ods_aredn_node_online_count`
4. 清洗在线节点详情
5. 对节点做地理增强
6. 获取当前 `batch_no`
7. 写入 `ods_aredn_node_online_details`
8. upsert 写入 `dim_aredn_nodes_detail`
9. 同步写入 Neo4j 节点与关系

### 4.2 执行方式

AREDN 不采用 `allstarlink.node_topology` 那种常驻队列消费模式，而采用单次整批快照模式。

执行建议：

1. 任务启动后先对齐到下一个整点
2. 申请 Redis 运行锁
3. 生成新的 `batch_no`
4. 执行整批抓取和同步
5. 释放锁
6. 休眠到下一个整点

## 5. 调度设计

### 5.1 调度模式

当前落地实现使用 `ScheduleSpec(mode="continuous")`，由 job 内部自行控制整点对齐与批次执行。

当前配置建议：

1. `mode = "continuous"`
2. `interval_seconds = 3600`
3. `timeout_seconds` 按单批执行时长预留
4. `cooldown_seconds` 用于失败后重试

说明：

1. scheduler 负责拉起长期运行任务
2. `aredn.online_snapshot` 在 job 内部执行“对齐整点 -> 抢锁 -> 跑批 -> 休眠到下一整点”
3. 这样可以复用统一调度器，同时避免为整点逻辑单独改造全局 scheduler

### 5.2 整点执行策略

整点执行不通过修改全局 scheduler 实现，而在 `job` 中自行完成：

1. 计算距离下一个整点的秒数
2. 首轮执行前先 sleep 到整点
3. 每轮结束后再次计算到下一个整点的秒数
4. 防止因为程序重启或单轮耗时漂移导致执行时间逐步偏移

## 6. Redis 锁与批次状态设计

### 6.1 锁的用途

Redis 主要承担两类职责：

1. 任务互斥
2. 批次状态记录

### 6.2 建议的 Redis Key

建议使用：

1. `aredn:online_snapshot:run_lock`
   - 任务运行锁
   - 保证同一时间只有一个 AREDN 批次在运行

2. `aredn:online_snapshot:state`
   - 记录当前任务状态
   - 例如 `idle / running / failed / success`

3. `aredn:online_snapshot:current_batch`
   - 记录当前运行批次号

4. `aredn:online_snapshot:last_success_batch`
   - 记录最近成功批次

5. `aredn:online_snapshot:last_failed_batch`
   - 记录最近失败批次

### 6.3 中断恢复策略

程序中断后不做断点续跑，而是采用“新批次整批重跑”：

1. 上一轮失败批次保留失败状态
2. 重启后重新申请锁
3. 生成新的 `batch_no`
4. 基于新快照重新执行整批同步

原因：

1. `out.json` 本身就是聚合快照
2. 断点续跑收益小
3. 整批重跑更简单、更稳定

## 7. 事务与一致性设计

### 7.1 不做跨存储统一事务

不建议也不实现：

1. Redis + MySQL + Neo4j 的全局事务
2. 程序中断后跨存储统一回滚

原因：

1. Redis、MySQL、Neo4j 不共享事务边界
2. 分布式事务复杂度过高
3. 不符合当前项目轻量化目标

### 7.2 推荐做法

采用：

1. MySQL 局部事务
2. Neo4j 幂等写
3. Redis 记录状态
4. 失败后新批次重跑

### 7.3 幂等写原则

幂等写的含义是：

1. 同一份数据重复执行写入
2. 最终结果与执行一次一致
3. 不会因为重复执行而产生脏数据

推荐策略：

1. MySQL 明细表按 `name + batch_no` 全量追加
2. Neo4j 节点使用 `MERGE`
3. Neo4j 关系使用批次维度更新或重建

## 8. 数据模型设计

### 8.1 Payload 层

建议建立：

1. `ArednWorldMapPayload`
2. `ArednWorldMapNodePayload`

作用：

1. 承载 `out.json` 原始结构
2. 将 `nodeInfo[].data` 拍平成单节点 payload

### 8.2 Domain 层

建议建立：

1. `ArednNodeSnapshot`
2. `ArednOnlineCount`
3. `ArednRuntimeState`

#### `ArednNodeSnapshot` 关键字段

1. `name`
2. `callsign`
3. `node_details`
4. `tunnels`
5. `lat`
6. `lon`
7. `mlat`
8. `mlon`
9. `gridsquare`
10. `meshrf`
11. `sysinfo`
12. `interfaces`
13. `link_info`
14. `firstseen`
15. `lastseen`
16. `connections`
17. `continent`
18. `country`
19. `city`
20. `batch_no`

### 8.3 Record 层

建议建立：

1. `ArednOnlineDetailRecord`
2. `ArednOnlineCountRecord`
3. `ArednDimDetailRecord`
4. `ArednGraphNodeRecord`
5. `ArednGraphLinkRecord`

## 9. 业务规则

### 9.1 节点名称与呼号

AREDN 节点名称取：

- `data.node`

呼号提取规则：

1. 优先按第一个 `-` 切分
2. 左侧部分作为 `callsign`
3. 若无 `-`，则整串作为 `callsign`

例如：

- `AA2CP-Brooklyn-NY-TUN` -> `AA2CP`

### 9.2 连接关系

`link_info` 为连接信息。

规则：

1. `link_info.<ip>.hostname` 作为连接目标节点名称
2. `link_info.<ip>.linkType` 作为关系属性
3. `ip` 只是邻居节点 IP，不作为节点主标识

### 9.3 坐标使用规则

AREDN 图节点主坐标优先采用：

1. `mlat`
2. `mlon`

原因：

1. `mlat/mlon` 为更精确坐标
2. `lat/lon` 仍保留在原始层落库

### 9.4 地理增强

地理增强输入：

1. 优先 `mlat/mlon`
2. 没有则回退 `lat/lon`

增强结果：

1. `continent`
2. `country`
3. `city`

## 10. MySQL 设计

### 10.1 在线节点数量表

表：

- `ods_aredn_node_online_count`

写入策略：

1. 每轮插入一条统计记录
2. `timestamp` 使用本地抓取时间

### 10.2 在线节点详情表

表：

- `ods_aredn_node_online_details`

写入策略：

1. 使用 `name + batch_no` 作为批次维度唯一键
2. 每轮使用 `INSERT`
3. 保留每个批次的全量在线明细历史

落库字段：

1. `name`
2. `callsign`
3. `node_details`
4. `tunnels`
5. `lat`
6. `lon`
7. `mlat`
8. `mlon`
9. `gridsquare`
10. `meshrf`
11. `sysinfo`
12. `interfaces`
13. `link_info`
14. `lastseen`
15. `firstseen`
16. `batch_no`

### 10.3 AREDN DIM 当前态明细表

表：

- `dim_aredn_nodes_detail`

用途：

1. 保存每个 AREDN 节点的最新状态
2. 供节点列表、节点画像、设备画像、基础检索直接查询
3. 保留核心结构化字段，同时保留原始 JSON 便于追溯和后续扩展

主键与唯一键建议：

1. 自增主键 `id`
2. 业务唯一键 `name`
3. 依赖 `UNIQUE KEY uk_name (name)` 支撑 upsert

写入策略：

1. 同一批次先插入 `ods_aredn_node_online_count`
2. 同一批次追加写入 `ods_aredn_node_online_details`
3. 同一批次对 `dim_aredn_nodes_detail` 执行 `INSERT ... ON DUPLICATE KEY UPDATE`
4. `ods + dim` 共享同一个 MySQL 本地事务
5. `firstseen` 在 upsert 时保留更早值，不被较新的批次覆盖

DIM 建议字段：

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

字段抽取规则：

1. `dtdlink_ip` 取 `interfaces[].name = br-dtdlink` 对应的 `ip`
2. `mesh_gateway` 与 `mesh_supernode` 在写 DIM 前统一清洗为 `0/1`
3. `description`、`rf_mode`、`freememory` 等可缺失字段允许为 `NULL`
4. 原始 JSON 保留在 DIM，用于问题排查和后续补充拆字段

当前约束说明：

1. `dtdlink_ip` 表示 `br-dtdlink` 接口 IP，不等价于节点唯一主 IP
2. 不是所有节点都有 `br-dtdlink`
3. `interfaces` 在部分节点上可能为空数组，因此 `dtdlink_ip` 允许为空

## 11. Neo4j 设计

### 11.1 节点定义

节点标签建议继续使用：

- `Node`

节点属性：

1. `active`
2. `batch_no`
3. `callsign`
4. `name`
5. `connections`
6. `continent`
7. `country`
8. `city`
9. `lat`
10. `lon`
11. `node_type = "Aredn"`
12. `interfaces`
13. `unique_id = name_batch_no`
14. `create_time`
15. `update_time`

### 11.2 关系定义

关系类型：

- `CONNECTED_TO`

关系属性：

1. `batch_no`
2. `linkType`
3. `create_time`
4. `update_time`

### 11.3 图写入策略

建议：

1. 先批量 upsert 所有节点
2. 再批量创建或更新关系
3. 只为本轮已存在的节点对建立关系
4. 不清理历史批次图，按 `unique_id = name_batch_no` 保留多批次快照

## 12. 模块主流程

单轮任务流程如下：

```text
online_snapshot_job
-> 对齐到整点
-> 申请 Redis 运行锁
-> 创建 batch_no
-> client 拉取 out.json
-> parser / mapper 清洗节点
-> 统计在线节点数
-> MySQL 事务写入 count 和 details
-> 对节点做地理增强
-> Neo4j 节点 MERGE
-> Neo4j 关系同步
-> 更新 Redis 状态
-> 释放锁
-> 休眠到下一个整点
```

## 13. 日志建议

建议在以下关键步骤打日志：

1. 开始抓取 `out.json`
2. 抓取成功与节点数
3. 当前 `batch_no`
4. 在线节点数写入成功
5. MySQL 详情追加写入成功数量
6. Neo4j 节点同步成功数量
7. Neo4j 关系同步成功数量
8. 地理增强失败数量
9. Redis 锁获取与释放

## 14. 结论

AREDN 模块最适合采用：

1. 单接口整批抓取
2. 单任务整点执行
3. Redis 锁控制互斥
4. MySQL 局部事务
5. Neo4j 幂等写
6. 失败后以新批次重新执行
7. 在 V3 运行时下可与其他 source module 同时加载和调度

这套方案最符合当前项目的轻量化架构目标。
