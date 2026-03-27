# Redis 键清单

本文档列出项目中所有 Redis 键及其用途。

## 键的命名规范

- 使用冒号 `:` 作为分隔符
- 格式：`<模块/数据源>:<功能>:<具体用途>`
- 确保不同模块的键互不冲突

---

## 1. 全局批次管理

### `batch:hour:<YYYYMMDDHH>`
- **类型**: String
- **值**: 批次号（如 `2026032610`）
- **用途**: 小时级批次注册表，存储当前小时的全局批次号
- **示例**:
  - Key: `batch:hour:2026032610`
  - Value: `2026032610`
- **TTL**: 无（永久）
- **来源**: `src/link_scraper/utils/batch_manager.py:76`
- **说明**:
  - 所有模块在同一小时内共享同一个 `batch_no`
  - 使用 `nx=True` 确保只创建一次
  - 格式：`YYYYMMDDHH`（年月日时）

---

## 2. AllStarLink 模块

### 2.1 优先级队列相关

#### `allstarlink:task_queue`
- **类型**: Sorted Set (ZSet)
- **成员**: 节点 ID（字符串）
- **分数**: 优先级（整数，越大优先级越高）
- **用途**: 存储待抓取详情的节点 ID，按优先级排序
- **示例**:
  ```
  ZADD allstarlink:task_queue 3 "123456"
  ZADD allstarlink:task_queue 2 "789012"
  ```
- **来源**: `src/link_scraper/task_queue/priority_queue.py:22`

#### `allstarlink:task_set`
- **类型**: Set
- **成员**: 节点 ID（字符串）
- **用途**: 快速判断节点是否已在队列中，避免重复入队
- **示例**:
  ```
  SADD allstarlink:task_set "123456"
  SISMEMBER allstarlink:task_set "123456"  → 1
  ```
- **来源**: `src/link_scraper/task_queue/priority_queue.py:23`

#### `allstarlink:task_queue:batch_lock`
- **类型**: String
- **值**: `"locked"`
- **用途**: 批量入队操作的互斥锁
- **TTL**: 120 秒
- **来源**: `src/link_scraper/task_queue/priority_queue.py:24`
- **说明**:
  - 防止多个 scanner 同时批量入队
  - 使用 `nx=True` 实现分布式锁

### 2.2 节点列表快照

#### `allstarlink:node_list_snapshot:last_summary`
- **类型**: String (JSON)
- **值**: 最新快照摘要
- **用途**: 存储 AllStarLink 最新的节点列表快照摘要
- **示例**:
  ```json
  {
    "source_name": "allstarlink",
    "batch_no": "2026032610",
    "status": "running|success",
    "captured_at": "2026-03-26T10:15:00",
    "node_count": 11531,
    "connected_node_count": 6075
  }
  ```
- **来源**: `src/link_scraper/modules/allstarlink/repositories/node_list_snapshot_repository.py:21`
- **说明**:
  - 当 topology 队列清空后，状态会从 `running` 更新为 `success`
  - 用于监控和状态查询

### 2.3 在线节点数统计

#### `asl_node_online_count_key`
- **类型**: String
- **值**: 上次扫描的小时标识（如 `2026032610`）
- **用途**: 记录 `node_online_count` 任务上次执行的小时，用于幂等性控制
- **来源**: `src/link_scraper/modules/allstarlink/repositories/node_online_count_repository.py:12`
- **说明**:
  - 避免同一小时内重复统计在线节点数
  - 任务成功后更新为当前小时标识

---

## 3. AREDN 模块

### 3.1 任务运行控制

#### `aredn:online_snapshot:run_lock`
- **类型**: String
- **值**: UUID token（如 `a1b2c3d4-e5f6-...`）
- **用途**: AREDN 快照任务的运行锁，确保同一时刻只有一个任务实例运行
- **TTL**: 默认 7200 秒（2小时）
- **来源**: `src/link_scraper/modules/aredn/jobs/online_snapshot_job.py:28`
- **说明**:
  - 使用 `nx=True` 获取锁
  - 任务完成后验证 token 一致才释放锁
  - 启动恢复时会清理 stale lock

#### `aredn:online_snapshot:state`
- **类型**: String (JSON)
- **值**: 任务状态信息
- **用途**: 持久化 AREDN 任务的运行状态，用于失败恢复
- **示例**:
  ```json
  {
    "status": "running|success|failed",
    "batch_no": "2026032610",
    "updated_at": "2026-03-26T10:03:11.960000"
  }
  ```
- **来源**: `src/link_scraper/modules/aredn/jobs/online_snapshot_job.py:29`
- **说明**:
  - `status=running`: 任务正在执行
  - `status=success`: 任务执行成功
  - `status=failed`: 任务执行失败，需要恢复

### 3.2 批次追踪

#### `aredn:online_snapshot:current_batch`
- **类型**: String
- **值**: 当前批次号（如 `2026032610`）
- **用途**: 记录 AREDN 任务当前正在处理的批次号
- **来源**: `src/link_scraper/modules/aredn/jobs/online_snapshot_job.py:30`

#### `aredn:online_snapshot:last_success_batch`
- **类型**: String
- **值**: 最近成功的批次号
- **用途**: 记录 AREDN 任务最近一次成功执行的批次号
- **来源**: `src/link_scraper/modules/aredn/jobs/online_snapshot_job.py:31`
- **说明**: 成功执行后更新，用于监控和统计

#### `aredn:online_snapshot:last_failed_batch`
- **类型**: String
- **值**: 最近失败的批次号
- **用途**: 记录 AREDN 任务最近一次失败的批次号
- **来源**: `src/link_scraper/modules/aredn/jobs/online_snapshot_job.py:32`
- **说明**: 失败时更新，用于故障排查

---

## 4. 地理增强缓存

### `geo:reverse:<lat>_<lon>`
- **类型**: String (JSON)
- **值**: 地理逆向解析结果
- **用途**: 缓存经纬度到地理位置信息的映射，避免重复查询
- **示例**:
  - Key: `geo:reverse:40.62733_-73.93861`
  - Value:
    ```json
    {
      "geo_country_code": "US",
      "continent": "NA",
      "city": "New York"
    }
    ```
- **TTL**: 2,592,000 秒（30天）
- **来源**: `src/link_scraper/utils/geo_enricher.py:31-32`
- **说明**:
  - 格式化坐标为 6 位小数
  - 大幅提升地理增强性能

---

## 键的生命周期

| 键名模式 | 创建时机 | 更新时机 | 删除/过期时机 |
|---------|---------|---------|-------------|
| `batch:hour:*` | 每小时首次使用时 | 不更新 | 永久保留 |
| `allstarlink:task_queue` | 节点入队时 | 节点出队时 | 队列清空时可手动删除 |
| `allstarlink:task_set` | 节点入队时 | 节点出队时 | 队列清空时可手动删除 |
| `allstarlink:task_queue:batch_lock` | 批量入队开始 | - | 120秒后自动过期或操作完成手动删除 |
| `allstarlink:node_list_snapshot:last_summary` | 快照任务执行时 | 每次快照或状态变更 | 不过期，滚动更新 |
| `asl_node_online_count_key` | 首次统计时 | 每小时更新 | 不过期 |
| `aredn:online_snapshot:run_lock` | 任务开始时 | - | 任务完成释放或7200秒后自动过期 |
| `aredn:online_snapshot:state` | 任务开始时 | 状态变更时 | 不过期，滚动更新 |
| `aredn:online_snapshot:current_batch` | 任务开始时 | 每次执行时 | 不过期，滚动更新 |
| `aredn:online_snapshot:last_success_batch` | 首次成功时 | 每次成功时 | 不过期，滚动更新 |
| `aredn:online_snapshot:last_failed_batch` | 首次失败时 | 每次失败时 | 不过期，滚动更新 |
| `geo:reverse:*` | 首次查询时 | - | 30天后自动过期 |

---

## 数据一致性保证

### 1. AllStarLink 队列一致性
- `task_queue` (ZSet) 和 `task_set` (Set) 必须同步
- 入队：同时添加到 ZSet 和 Set
- 出队：同时从 ZSet 和 Set 移除
- 清空：同时删除两个键

### 2. AREDN 任务原子性
- 使用运行锁（`run_lock`）确保单实例执行
- 使用 token 验证锁的所有权
- 失败时通过状态键（`state`）触发恢复

### 3. 批次号全局唯一性
- 使用 `nx=True` 确保同一小时只创建一次
- 所有模块共享同一批次号注册表
- 批次号格式统一为 `YYYYMMDDHH`

---

## 监控和运维

### 检查队列大小
```bash
# AllStarLink 队列
redis-cli ZCARD allstarlink:task_queue

# 查看队列中所有任务
redis-cli ZRANGE allstarlink:task_queue 0 -1 WITHSCORES
```

### 查看当前批次
```bash
# 获取当前小时的批次号
redis-cli GET "batch:hour:$(date +%Y%m%d%H)"

# AREDN 当前批次
redis-cli GET aredn:online_snapshot:current_batch
```

### 检查任务状态
```bash
# AREDN 任务状态
redis-cli GET aredn:online_snapshot:state

# AllStarLink 快照摘要
redis-cli GET allstarlink:node_list_snapshot:last_summary
```

### 释放 AREDN 运行锁（紧急情况）
```bash
# 慎用！可能导致重复执行
redis-cli DEL aredn:online_snapshot:run_lock
```

### 清理队列（维护操作）
```bash
# 清空 AllStarLink 队列
redis-cli DEL allstarlink:task_queue
redis-cli DEL allstarlink:task_set
```

### 查看地理缓存命中情况
```bash
# 统计地理缓存数量
redis-cli KEYS "geo:reverse:*" | wc -l

# 查看特定坐标的缓存
redis-cli GET "geo:reverse:40.62733_-73.93861"
```

---

## 故障排查

### 问题：队列堆积
**检查**:
```bash
redis-cli ZCARD allstarlink:task_queue
redis-cli GET allstarlink:task_queue:batch_lock
```
**原因**: 可能是批量锁未释放
**解决**: 等待 120 秒自动过期，或手动删除锁

### 问题：AREDN 任务卡住
**检查**:
```bash
redis-cli GET aredn:online_snapshot:run_lock
redis-cli TTL aredn:online_snapshot:run_lock
redis-cli GET aredn:online_snapshot:state
```
**原因**: 可能是锁未释放或任务崩溃
**解决**: 等待自动恢复机制（30秒冷却后重试），或手动清理锁

### 问题：批次号混乱
**检查**:
```bash
# 检查当前小时批次号
redis-cli GET "batch:hour:$(date +%Y%m%d%H)"

# 检查各模块批次号
redis-cli GET aredn:online_snapshot:current_batch
redis-cli GET allstarlink:node_list_snapshot:last_summary | jq .batch_no
```
**原因**: 系统时间不同步
**解决**: 确保所有服务器时间同步（使用 NTP）

---

## 最佳实践

1. **不要手动修改数据键**: 除非在紧急故障恢复场景
2. **监控 TTL**: 确保带 TTL 的键正常过期
3. **定期检查队列大小**: 避免队列无限增长
4. **备份重要状态键**: `batch:hour:*`、`*:state`、`*:last_summary` 等
5. **使用不同的 Redis DB**: 生产、测试环境隔离（可选）

---

**更新日期**: 2026-03-27
**文档版本**: v1.0
