# AREDN 数据源模块实现清单

本文档用于指导后续代码落地，按模块拆分实现任务。

## 1. 目录改造

### 1.1 模块替换

需要完成：

1. 将 `src/link_scraper/modules/other_source/` 改造成 `src/link_scraper/modules/aredn/`
2. 更新模块名为 `aredn`
3. 更新 bootstrap 中的模块注册逻辑

### 1.2 目录创建

需要创建：

1. `jobs/`
2. `schedules/`
3. `services/`
4. `repositories/`
5. `source/`
6. `models/payload/`
7. `models/domain/`
8. `models/record/`
9. `mappers/`
10. `utils/`

## 2. 配置实现

需要完成：

1. 在 `config/settings.py` 中新增 `ArednSourceConfig`
2. 在 `config/settings.py` 中新增 `ArednTaskConfig`
3. 在 `config/settings.py` 中新增 `ArednRuntimeConfig`
4. 在 `Settings` 中新增 `settings.aredn`

建议环境变量：

1. `AREDN_ENABLED`
2. `AREDN_ONLINE_JSON_URL`
3. `AREDN_ONLINE_SNAPSHOT_ENABLED`
4. `AREDN_ONLINE_SNAPSHOT_TIMEOUT_SECONDS`
5. `AREDN_ONLINE_SNAPSHOT_COOLDOWN_SECONDS`

## 3. Source 层实现

### 3.1 Client

需要完成：

1. 请求 `https://worldmap.arednmesh.org/data/out.json`
2. 增加超时控制
3. 增加抓取开始/结束日志
4. 返回 `ArednWorldMapPayload`

### 3.2 Parser

需要完成：

1. 拍平 `nodeInfo[].data`
2. 提取 `name`
3. 提取 `callsign`
4. 解析 `link_info`
5. 统计连接数
6. 选择有效坐标

### 3.3 Mapper

需要完成：

1. `payload -> domain`
2. `domain -> mysql record`
3. `domain -> neo4j record`

## 4. 模型实现

### 4.1 Payload

需要完成：

1. `ArednWorldMapPayload`
2. `ArednWorldMapNodePayload`

### 4.2 Domain

需要完成：

1. `ArednNodeSnapshot`
2. `ArednOnlineCount`
3. `ArednRuntimeState`

### 4.3 Record

需要完成：

1. `ArednOnlineDetailRecord`
2. `ArednOnlineCountRecord`
3. `ArednGraphNodeRecord`
4. `ArednGraphLinkRecord`

## 5. 工具实现

### 5.1 呼号提取

需要完成：

1. 新增 `utils/callsign.py`
2. 按 `name` 第一个 `-` 提取 `callsign`

### 5.2 地理增强

需要完成：

1. 复用或接入当前项目已有地理增强能力
2. 优先使用 `mlat/mlon`
3. 回填 `continent / country / city`

## 6. Repository 实现

### 6.1 MySQL

需要完成：

1. 插入 `ods_aredn_node_online_count`
2. 插入 `ods_aredn_node_online_details`
3. upsert `dim_aredn_nodes_detail`
4. count + ods detail + dim 写入放入 MySQL 局部事务

### 6.2 Neo4j

需要完成：

1. 批量 upsert AREDN 节点
2. 批量同步 `CONNECTED_TO` 关系
3. 使用 `MERGE` 或等价幂等策略

## 7. Service 实现

需要完成：

1. 抓取 `out.json`
2. 统计在线节点数量
3. 获取 `batch_no`
4. 地理增强
5. 调 repository 写入 MySQL
6. 调 repository 写入 Neo4j
7. 更新 Redis 状态

当前已补充实现：

1. `domain -> dim record`
2. `interfaces` 中提取 `br-dtdlink` 对应 `dtdlink_ip`
3. `mesh_gateway` / `mesh_supernode` 统一清洗为 `0/1`
4. `dim_aredn_nodes_detail` 采用 `name` 唯一键 upsert 当前态

## 8. Job 实现

需要完成：

1. 新建 `aredn.online_snapshot` job
2. 启动时对齐到下一个整点
3. 每轮执行前申请 Redis 运行锁
4. 每轮执行后释放 Redis 锁
5. 失败时记录失败批次
6. 成功时记录成功批次

## 9. Schedule 实现

需要完成：

1. `mode = interval`
2. `interval_seconds = 3600`
3. timeout / cooldown 接入配置

## 10. Redis 状态实现

需要完成：

1. `aredn:online_snapshot:run_lock`
2. `aredn:online_snapshot:state`
3. `aredn:online_snapshot:current_batch`
4. `aredn:online_snapshot:last_success_batch`
5. `aredn:online_snapshot:last_failed_batch`

## 11. 日志实现

需要完成：

1. out.json 抓取日志
2. batch_no 日志
3. Redis 锁日志
4. 在线节点数写入日志
5. MySQL 明细 upsert 日志
6. Neo4j 节点同步日志
7. Neo4j 关系同步日志
8. 失败原因日志

## 12. 测试清单

需要补充测试：

1. `source client` 正常解析 `out.json`
2. `callsign` 提取测试
3. `link_info` 关系提取测试
4. `online count` 写入测试
5. `details` upsert SQL 测试
6. `neo4j` 节点与关系写入测试
7. `job` 整点对齐逻辑测试
8. `redis lock` 互斥测试
9. 中断后新批次重跑逻辑测试

## 13. 实施顺序建议

推荐顺序：

1. 改模块名与目录
2. 接入 settings
3. 实现 payload/domain
4. 实现 client/parser/mapper
5. 实现 repository
6. 实现 service
7. 实现 job/schedule
8. 接入 bootstrap
9. 补测试
10. 补文档

## 14. 交付标准

完成标准：

1. `aredn` 模块可被 app 正常装配
2. 每小时整点执行一次
3. 能正确抓取 `out.json`
4. 能写入 `ods_aredn_node_online_count`
5. 能 upsert `ods_aredn_node_online_details`
6. 能写入 Neo4j 节点与关系
7. Redis 锁和批次状态正常工作
8. 单元测试通过
