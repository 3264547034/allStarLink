# BrandMeister 拓扑数据存储策略

## 1. 文档范围

本文档基于当前仓库 `py_scraper` 内 BrandMeister 模块的实际代码实现，说明以下内容：

1. BrandMeister 拓扑数据的整体存储策略
2. MySQL 与 Neo4j 的职责分工
3. Neo4j 中的节点模型
4. Neo4j 中的关系模型与关系字段
5. TG 拓扑关系的时态更新策略

代码基准位置：

1. `py_scraper/src/link_scraper/modules/brandmeister/repositories/brandmeister_graph_repository.py`
2. `py_scraper/src/link_scraper/modules/brandmeister/repositories/brandmeister_mysql_repository.py`
3. `py_scraper/src/link_scraper/modules/brandmeister/source/mapper.py`
4. `py_scraper/resource/database/init.sql`

## 2. 总体策略

BrandMeister 拓扑数据采用“双存储”策略：

1. MySQL 负责结构化快照和当前态维度数据
2. Neo4j 负责拓扑节点与关系数据

其中：

1. MySQL 的 `ODS` 表负责保留按批次的历史快照
2. MySQL 的 `DIM` 表负责保留最新状态
3. Neo4j 节点采用 `MERGE + SET` 的最新态覆盖策略
4. Neo4j 关系采用“时态边”策略，保留关系开始时间与结束时间

## 3. 批次与时间语义

BrandMeister 模块按 `batch_no` 组织一轮抓取结果。

在图数据中：

1. 当前仍然有效的关系，`end_time = null`
2. 当前轮次中不再存在的旧关系，不删除，而是将 `end_time` 写为关闭时间
3. 关闭时间当前实现为 `batch_no` 对应时间的前一小时

这意味着图关系不是“全量删重建”，而是：

1. 活跃关系续写
2. 新关系新增
3. 失效关系闭边

## 4. MySQL 存储分工

### 4.1 TG 数据

TG 数据会同时写入两张表：

1. `ods_bm_talkgroup_all_1h`
2. `dim_bm_talkgroup`

策略如下：

1. `ods_bm_talkgroup_all_1h`
   保存每个批次的 TG 快照，唯一键为 `(batch_no, tg_id)`，适合追溯历史。
2. `dim_bm_talkgroup`
   保存每个 TG 的最新状态，唯一键为 `tg_id`，适合当前态查询。

当前写入字段包括：

1. `batch_no`
2. `snapshot_time`
3. `tg_id`
4. `name`
5. `connections`
6. `country`

### 4.2 其他拓扑对象

BrandMeister 其他对象也采用相同策略：

1. `device`
   写 `ods_bm_device_all_1h` 和 `dim_bm_device`
2. `master`
   写 `ods_bm_master_all_1h` 和 `dim_bm_master`
3. `cluster`
   写 `ods_bm_cluster_all_1h` 和 `dim_bm_cluster`

因此，MySQL 主要承担：

1. 快照归档
2. 最新维表查询
3. 统计与结构化字段存储

MySQL 当前不直接承担 Neo4j 那种时态拓扑边的主查询职责。

## 5. Neo4j 节点模型

当前 BrandMeister 在 Neo4j 中维护四类节点：

1. `bm_device`
2. `bm_master`
3. `bm_cluster`
4. `bm_talkgroup`

### 5.1 bm_device

节点唯一标识：

1. `device_type`
2. `node_id`

代码中使用：

```cypher
MERGE (d:bm_device {device_type: node.device_type, node_id: node.node_id})
```

节点字段：

1. `device_type`
2. `node_id`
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
22. `priorityDescription`
23. `description`
24. `last_batch_no`
25. `create_time`
26. `update_time`

说明：

1. `create_time` 首次创建时写入，后续保留原值
2. `update_time` 每次同步覆盖
3. `last_batch_no` 记录最后一次更新所属批次

### 5.2 bm_master

节点唯一标识：

```cypher
MERGE (m:bm_master {master_id: node.master_id})
```

节点字段：

1. `master_id`
2. `country`
3. `address`
4. `connections`
5. `last_batch_no`
6. `create_time`
7. `update_time`

### 5.3 bm_cluster

节点唯一标识：

```cypher
MERGE (c:bm_cluster {cluster_id: node.cluster_id})
```

节点字段：

1. `cluster_id`
2. `name`
3. `master_id`
4. `country`
5. `talkgroup`
6. `repeaters_only`
7. `connections`
8. `last_batch_no`
9. `create_time`
10. `update_time`

### 5.4 bm_talkgroup

节点唯一标识：

```cypher
MERGE (tg:bm_talkgroup {tg_id: node.tg_id})
```

节点字段：

1. `tg_id`
2. `name`
3. `country`
4. `connections`
5. `last_batch_no`
6. `create_time`
7. `update_time`

说明：

1. `connections` 来自当前批次中 `talkgroup/{tg_id}/devices` 返回设备数
2. `country` 由 TG 号段规则推导，不是直接来自 BrandMeister API 原字段

## 6. Neo4j 关系模型

当前 BrandMeister 在 Neo4j 中维护三类关系：

1. `BM_DEVICE_ON_MASTER`
2. `BM_CLUSTER_ON_MASTER`
3. `BM_DEVICE_ACTIVE_ON_TG`

### 6.1 BM_DEVICE_ON_MASTER

方向：

```text
(bm_device) -> (bm_master)
```

关系字段：

1. `start_time`
2. `end_time`
3. `batch_no`
4. `source`
5. `create_time`
6. `update_time`

说明：

1. 当设备仍挂在同一个 master 上时，只更新已有活动边
2. 当设备切换 master 或不再存在该关系时，旧边会被闭合并写入 `end_time`

### 6.2 BM_CLUSTER_ON_MASTER

方向：

```text
(bm_cluster) -> (bm_master)
```

关系字段：

1. `start_time`
2. `end_time`
3. `batch_no`
4. `source`
5. `create_time`
6. `update_time`

说明：

1. 当前活动边以 `end_time = null` 表示
2. 旧边不删除，而是设置 `end_time`

### 6.3 BM_DEVICE_ACTIVE_ON_TG

方向：

```text
(bm_device) -> (bm_talkgroup)
```

该关系是 BrandMeister TG 拓扑的核心关系。

关系字段：

1. `start_time`
2. `end_time`
3. `batch_no`
4. `source`
5. `slot`
6. `create_time`
7. `update_time`

字段含义：

1. `start_time`
   该设备在该 TG 关系的开始时间
2. `end_time`
   该关系的结束时间，`null` 表示当前仍有效
3. `batch_no`
   最后一次更新该关系时对应的批次号
4. `source`
   固定来源标识，当前为 `brandmeister`
5. `slot`
   设备在该 TG 上对应的时隙信息
6. `create_time`
   关系创建时间
7. `update_time`
   最近一次更新该关系的时间

## 7. TG 拓扑关系的更新策略

TG 关系同步入口为：

1. 先抓取 `/talkgroup`
2. 再对每个 `tg_id` 抓取 `/talkgroup/{tg_id}/devices`
3. 将返回设备列表映射为 `BM_DEVICE_ACTIVE_ON_TG`

关系更新规则如下。

### 7.1 新关系创建

当本轮 TG 设备列表中出现某个 `device -> tg` 关系，且图库中不存在同一对节点且 `end_time = null` 的活动边时：

1. 创建新边 `BM_DEVICE_ACTIVE_ON_TG`
2. 写入 `start_time`
3. 写入 `batch_no`
4. 写入 `source`
5. 写入 `slot`
6. 写入 `create_time`
7. 写入 `update_time`

### 7.2 活跃关系续写

当本轮关系仍然存在，且图库中已存在活动边时：

1. 不新增新边
2. 仅更新已有边的 `batch_no`
3. 更新 `source`
4. 更新 `slot`
5. 更新 `update_time`

### 7.3 失效关系闭边

当某个 TG 在本轮抓到的设备列表中已经不包含历史活动设备时：

1. 找出该 TG 上当前 `end_time = null` 的活动边
2. 对其中不在本轮 `active_device_ids` 内的边执行关闭
3. 将 `end_time` 写为上一小时对应时间点
4. 将 `update_time` 写为当前快照时间

因此，判断当前活跃 TG 关系的标准是：

```cypher
MATCH ()-[r:BM_DEVICE_ACTIVE_ON_TG]->()
WHERE r.end_time IS NULL
RETURN r
```

判断历史已断开关系的标准是：

```cypher
MATCH ()-[r:BM_DEVICE_ACTIVE_ON_TG]->()
WHERE r.end_time IS NOT NULL
RETURN r
```

## 8. 缓存与队列层策略

BrandMeister 在 Redis 中维护的是“批次队列缓存”和“任务状态缓存”，不是最终拓扑主存储。

TG 相关 Redis key 主要包括：

1. `bm:queue:talkgroup:{batch_no}`
2. `bm:retry:talkgroup:{batch_no}`
3. `bm:task:status:talkgroup:{batch_no}`
4. `bm:batch:meta:{batch_no}`
5. `bm:pending_batches:talkgroup`

策略如下：

1. 主队列缓存待处理的 TG
2. 重试队列缓存超时后待重试的 TG
3. 状态 key 缓存本轮运行状态和计数
4. 批次完成后清理队列 key
5. 所有相关 key 默认 TTL 为 3 小时

因此，Redis 在 BrandMeister 中的角色是：

1. 运行时缓存
2. 任务状态缓存
3. 队列缓冲

而不是长期拓扑存储介质。

## 9. 当前查询建议

### 9.1 查询当前活跃的 TG 关系

```cypher
MATCH (d:bm_device)-[r:BM_DEVICE_ACTIVE_ON_TG]->(tg:bm_talkgroup)
WHERE r.end_time IS NULL
RETURN d, r, tg
LIMIT 200
```

### 9.2 查询历史已断开的 TG 关系

```cypher
MATCH (d:bm_device)-[r:BM_DEVICE_ACTIVE_ON_TG]->(tg:bm_talkgroup)
WHERE r.end_time IS NOT NULL
RETURN d, r, tg
LIMIT 200
```

### 9.3 统计 TG 关系总量与已闭边数量

```cypher
MATCH ()-[r:BM_DEVICE_ACTIVE_ON_TG]->()
RETURN count(r) AS total, count(r.end_time) AS closed_count
```

## 10. 结论

BrandMeister 当前拓扑数据存储策略可以概括为：

1. MySQL 保存快照与最新维度数据
2. Neo4j 保存节点与时态关系
3. Redis 仅承担批次缓存、状态缓存与重试队列角色
4. TG 拓扑核心关系为 `BM_DEVICE_ACTIVE_ON_TG`
5. 图关系采用“保留历史边 + 闭边”策略，而不是删除旧边

因此，BrandMeister 的图存储是面向“当前拓扑 + 历史演进”两种查询场景设计的。
