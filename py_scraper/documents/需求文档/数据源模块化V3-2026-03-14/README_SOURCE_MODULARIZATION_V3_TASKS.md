# 数据源模块化 V3 任务清单

本文档记录本轮 V3 重构的任务拆分与最终完成状态。

## 1. Phase 0 边界定义

状态：已完成

完成内容：

1. 明确 `app / modules / database / sources` 的边界
2. 明确 `main.py` 只做启动
3. 明确业务尽量收进 `modules/<source>/`

## 2. Phase 1 运行框架

状态：已完成

完成内容：

1. 新增 `app/bootstrap.py`
2. 新增 `app/container.py`
3. 新增 `app/context.py`
4. 新增 `app/contracts.py`
5. 新增 `app/scheduler.py`
6. 新增 `app/task_registry.py`
7. `main.py` 收敛成启动入口

## 3. Phase 2 Source Module 骨架

状态：已完成

完成内容：

1. 新增 `modules/allstarlink/module.py`
2. 新增 `modules/other_source/module.py`
3. `bootstrap` 已支持按 `source_name` 装配模块

## 4. Phase 3 AllStarLink 主链迁移

状态：已完成

完成内容：

1. `node_topology` 已迁入 `modules/allstarlink`
2. 主链拆分为 `jobs / schedules / services / repositories`
3. 主链已不再依赖旧 `scrapers/` 和旧 `services/`
4. Redis 队列、节点扫描、详情消费、图写入、MySQL 写入已全部接到模块内实现

## 5. Phase 4 持久化语义下沉

状态：已完成

完成内容：

1. 旧全局 `repositories/` 已删除
2. Neo4j 写入语义已落到 `modules/allstarlink/repositories`
3. MySQL `dim_nodes` 更新语义已落到 `modules/allstarlink/repositories`
4. MySQL `ods_nodes_details` 插入语义已落到 `modules/allstarlink/repositories`
5. `database/` 只保留基础执行能力

说明：

- `repositories` 现在直接负责业务 SQL / Cypher 执行
- 不再额外引入 `gateway` 层

## 6. Phase 5 第二个 AllStarLink 任务

状态：已完成

完成内容：

1. 新增 `node_list_snapshot` 任务
2. 任务只负责在线节点列表摘要
3. 当前只写 Redis 最新摘要
4. 已移除对不存在表 `ods_node_list_snapshots` 的写入逻辑

## 7. Phase 6 Source 层收口

状态：已完成

完成内容：

1. `allstarlink` source 实现已收进 `modules/allstarlink/source`
2. `other_source` source 骨架已收进 `modules/other_source/source`
3. 全局 `sources/` 已压缩为单文件注册层
4. `sources/base.py` 和 `sources/factory.py` 已删除

## 8. Phase 7 模型收口

状态：已完成

完成内容：

1. `payload` 模型已建立
   - `AslNodeOnlineListPayload`
   - `AslNodeDetailsPayload`
2. 领域模型已收进 `modules/allstarlink/models/domain`
3. 持久化记录模型已收进 `modules/allstarlink/models/record`
4. 原全局 `domain/` 已删除

## 9. Phase 8 配置收口

状态：已完成

完成内容：

1. 全局共享配置保留在 `config/settings.py`
2. `allstarlink` source URL 已下沉到 `settings.allstarlink.source`
3. 原 `settings.api` 配置链路已删除

## 10. Phase 9 日志增强

状态：已完成

完成内容：

1. 节点扫描关键日志已补充
2. `node_topology` MySQL 维表更新日志已补充
3. `node_topology` MySQL ODS 插入日志已补充
4. `node_topology` Neo4j 节点 upsert 日志已补充
5. `node_topology` Neo4j 拓扑关系更新/创建日志已补充
6. 离线节点删除日志已补充

## 11. 当前不做项

本轮明确不做：

1. 调度并发控制
2. `other_source` 真实业务接入
3. 第三个真实数据源接入

## 12. 当前验证结果

测试命令：

```bash
python -m unittest discover -s tests
```

结果：

1. `32` 个测试通过

## 13. 后续增量优化记录

### 13.1 节点地理增强性能优化

状态：已完成

完成内容：

1. `GeoEnricher` 保留 `reverse_geocoder` 方案，不切换数据源
2. 按运行平台区分查询模式
3. Windows 继续使用单进程 `mode=1`
4. Linux 等非 Windows 环境使用库默认模式
5. 地理增强改为异步调用链
6. 新增基于 Redis 的经纬度缓存
7. 缓存 key 使用四位小数精度的经纬度归一化
8. 缓存内容包含 `geo_country_code / continent / city`
9. Redis 缓存 TTL 固定为 `30` 天
10. 批量读取使用 `MGET`
11. 批量写入使用 `pipeline`

影响：

1. 首轮地理增强仍需加载 `reverse_geocoder` 数据并回填缓存
2. 后续相同坐标的节点可直接命中 Redis，显著减少重复逆地理查询
3. Linux 环境下批量增强性能优于原先统一 `mode=1` 的实现

### 13.2 Neo4j 启动阶段约束初始化移除

状态：已完成

完成内容：

1. 删除应用启动时对 Neo4j 约束初始化的调用
2. 删除 `GraphStorageManager.initialize()` 中原有的约束删除与重建逻辑
3. 保留空的 `initialize()` 以满足基础抽象接口，但不再执行 schema 变更

原因：

1. 原实现会在每次启动时先删除 `Node` 标签相关约束，再创建 `unique_id` 唯一约束
2. 该行为会增加启动成本
3. 该行为存在误删其他 `Node` 约束的风险
4. 对多实例启动和生产环境不友好

影响：

1. 应用启动不再修改 Neo4j schema
2. Neo4j 约束需由外部手工维护或单独迁移脚本维护

### 13.3 当前验证结果更新

测试命令：

```bash
python -m unittest discover -s tests -v
```

结果：

1. `37` 个测试通过
