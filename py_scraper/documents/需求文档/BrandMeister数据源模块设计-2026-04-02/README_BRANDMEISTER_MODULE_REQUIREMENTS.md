# BrandMeister 数据源模块需求文档

本文档用于明确 BrandMeister 数据源接入 `py_scraper` 的业务目标、交付范围、数据范围、调度方式和运行约束。

## 1. 建设目标

BrandMeister 模块的目标是：

1. 每小时整点抓取 BrandMeister 的核心公开数据
2. 将结构化结果写入 MySQL ODS / DIM
3. 将核心拓扑节点和关系写入 Neo4j
4. 支持后续按某一时刻查询设备、集群、房间号和服务器的拓扑关系
5. 为后续地图展示、在线态回放、设备关系分析提供统一数据底座

## 2. 业务范围

本期接入范围包括四类资源和三类关系。

### 2.1 资源节点

1. 设备节点
   - `repeater`
   - `hotspot`
   - `terminal`
2. 房间节点
   - `talkgroup`
3. 服务器节点
   - `master`
4. 集群节点
   - `cluster`

### 2.2 拓扑关系

1. 设备接入服务器
2. 设备连接房间
3. 集群归属服务器

说明：

1. `device -> cluster` 关系当前不作为首期强制交付项
2. 只有在 `cluster/{id}/members` 或其它可靠来源验证完成后才正式纳入

## 3. 数据源范围

本模块使用两类数据源。

### 3.1 官方公开 REST API

1. `/v2/master`
2. `/v2/device/byMaster/{id}`
3. `/v2/cluster`
4. `/v2/cluster/{id}/members`
5. `/v2/talkgroup`
6. `/v2/talkgroup/{id}/devices`
7. `/v2/device/{id}`
8. `/v2/device/{id}/profile`

### 3.2 网页实时在线列表通道

1. `infoService`
2. `getList`
   - 获取 `repeater + hotspot`
3. `getTerminal`
   - 获取 `terminal`

说明：

1. 官方 Swagger 文档不包含 `infoService`
2. 在线设备列表必须依赖 `infoService`
3. 主档与关系补全依赖 REST API

## 4. 需求拆分

### 4.1 MySQL 需求

需要写入以下 ODS / DIM 表：

1. `ods_bm_talkgroup_all_1h`
2. `ods_bm_master_all_1h`
3. `ods_bm_device_all_1h`
4. `ods_bm_cluster_all_1h`
5. `ods_bm_device_online_count_all_1h`
6. `dim_bm_talkgroup`
7. `dim_bm_master`
8. `dim_bm_device`
9. `dim_bm_cluster`

### 4.2 Neo4j 需求

需要写入以下节点：

1. `bm_device`
2. `bm_talkgroup`
3. `bm_master`
4. `bm_cluster`

需要写入以下关系：

1. `BM_DEVICE_ON_MASTER`
2. `BM_DEVICE_ACTIVE_ON_TG`
3. `BM_CLUSTER_ON_MASTER`

### 4.3 Redis 需求

Redis 需要承担：

1. 批次互斥
2. 任务队列
3. 批次状态记录
4. 历史遗留任务补偿调度

## 5. 时间和批次规则

### 5.1 执行频率

1. 每小时整点执行一次
2. 例如 `10:00:00`、`11:00:00`

### 5.2 batch_no 规则

1. `batch_no` 与 `start_time` 使用同一格式
2. 建议格式：`yyyyMMddHH`
3. 例如：`2026040214`

### 5.3 时间边界规则

1. 关系边 `start_time` 记录边首次生效的批次时间
2. 关系边 `end_time` 为空表示当前仍然有效
3. 当某条边在新批次中消失时，将其 `end_time` 更新为“当前批次时间减一小时”

## 6. 节点与关系唯一性要求

### 6.1 Neo4j 节点唯一性

节点不按批次追加，始终维护最新态。

唯一键要求：

1. `bm_device`
   - `device_type + node_id`
2. `bm_talkgroup`
   - `tg_id`
3. `bm_master`
   - `master_id`
4. `bm_cluster`
   - `cluster_id`

### 6.2 Neo4j 关系唯一性

对同一对端点、同一种关系类型：

1. 同一时刻最多只有一条 `end_time IS NULL` 的有效边
2. 新批次若仍命中，则不重复新增
3. 新批次若不命中，则结束旧边

## 7. 国家识别需求

### 7.1 Master 国家

1. 优先使用 `/v2/master` 返回的 `country`

### 7.2 Cluster 国家

1. `/v2/cluster` 不直接返回 `country`
2. 按前端规则使用 `cluster_id` 前缀解析国家代码

### 7.3 TalkGroup 国家

1. `/v2/talkgroup` 不直接返回 `country`
2. 按前端规则使用 `tg_id` 解析国家代码
3. 以 `9` 开头的 TG 视为 `Global`
4. `4000` 视为空国家

### 7.4 Device 国家

1. 优先使用 `/v2/device` 或 `/v2/device/byMaster` 返回的地理字段增强
2. 如缺失，可回退为地理增强结果

## 8. 地图与历史回放需求

某一时刻的在线拓扑查询思路如下：

1. 先从 MySQL ODS 表查询该时刻的在线设备列表和在线数量
2. 再根据 Neo4j 中各关系的 `start_time / end_time` 过滤出该时刻有效边
3. 将两者拼装为“该时刻在线节点 + 拓扑关系”

说明：

1. Neo4j 负责拓扑
2. MySQL ODS 负责在线态历史快照
3. 不要求 Neo4j 自身保留节点批次快照

## 9. 调度与并发需求

BrandMeister 模块拆成三个任务：

1. 设备与服务器任务
2. 集群任务
3. TalkGroup 任务

执行要求：

1. 每小时整点触发
2. 三个任务可并发执行
3. 每个任务有独立 Redis 状态 key
4. 集群和 TalkGroup 需使用独立任务队列

## 10. 遗留任务补偿需求

为避免“上一小时未处理完任务被下一小时覆盖”，需要支持双通道消费：

1. 主 worker
   - 处理当前批次任务
2. 补偿 worker
   - 处理历史遗留批次任务

要求：

1. 队列按 `batch_no` 隔离
2. 当前批次与历史批次不能共用同一个队列 key
3. 队列清理必须在当前批次任务全部完成后进行

## 11. 交付范围

本期必须交付：

1. BrandMeister 模块目录结构
2. Source / Service / Repository 实现
3. MySQL ODS / DIM 写入
4. Neo4j 节点与三类关系写入
5. Redis 批次状态与任务队列
6. 每小时整点任务
7. 基础测试和文档

本期可延期项：

1. `device -> cluster` 关系正式接入
2. 更细粒度终端配置画像
3. 历史关系回放接口封装
