# BrandMeister 数据源模块进度文档

本文档记录当前 `BrandMeister` 模块在 `py_scraper` 中的实际落地状态，以当前代码实现为准。

## 1. 当前结论

当前 BrandMeister 已完成主链路接入，具备以下能力：

1. `device_master`、`cluster`、`talkgroup` 三条任务链路可运行。
2. MySQL ODS / DIM 持久化已接入。
3. Neo4j 节点与关系写入已接入。
4. Redis 批次状态、队列、重试队列已接入。
5. BrandMeister 已拥有独立限流器，并采用与 AllStarLink 一致的请求节奏。

当前仍未完成的重点项：

1. `/v2/cluster/{id}/members` 尚未纳入正式主链路。
2. `device -> cluster` 关系尚未落地。
3. `models/payload/` 与 `models/record/` 仍主要是占位结构。
4. 更完整的 source 样本回归测试与 Neo4j 行为测试仍需补齐。

## 2. 运行时行为

### 2.1 限流与请求策略

1. BrandMeister 使用独立的 `brandmeister_rate_limiter`。
2. BrandMeister 与 AllStarLink 不共享同一个限流池。
3. 默认请求策略为 `60` 秒最多 `120` 次请求。
4. 每次请求前增加 `0.3-0.5` 秒随机延迟。
5. REST 与 realtime 请求都会经过 BrandMeister 自身的限流器。

### 2.2 超时与重试

1. `BRANDMEISTER_REQUEST_TIMEOUT_SECONDS` 默认值为 `300` 秒。
2. realtime 事件拉取具备事件级重试，默认 `3` 次。
3. 遇到 HTTP `429` 时会明确打印日志，再执行冷却与重试。
4. `talkgroup/{id}/devices` 单次获取超时单独设置为 `60` 秒。

## 3. 三条任务链路

### 3.1 `brandmeister.device_master`

当前实现：

1. 抓取 realtime 在线设备。
2. 抓取 `master` 列表。
3. 逐个拉取 `device/byMaster/{id}`。
4. 合并设备详情并落 MySQL / Neo4j。

### 3.2 `brandmeister.cluster`

当前实现：

1. 抓取 `cluster` 列表。
2. 按当前 `batch_no` 写入 Redis 队列。
3. 消费当前批次并落 MySQL / Neo4j。
4. 新批次启动前会清理该任务下所有旧批次 queue / retry key。

### 3.3 `brandmeister.talkgroup`

当前实现：

1. 抓取 `talkgroup` 列表。
2. 按当前 `batch_no` 写入 Redis 主队列。
3. 主队列按 `BRANDMEISTER_MAX_PARALLEL_JOBS` 并发消费。
4. 单个 `tg_id` 失败不会中断整轮批次。
5. 只有 `talkgroup/{id}/devices` 超时才会进入 retry 队列。
6. retry 队列由独立后台协程消费。
7. retry 最多尝试 `3` 次，耗尽后记失败并继续后续数据。

## 4. 旧批次处理策略

旧版文档中提到的“历史未完成批次补偿机制”已不再适用。

当前实现为：

1. `brandmeister.cluster` 与 `brandmeister.talkgroup` 已移除旧批次补偿 task。
2. 当前批次启动前，会先清理同任务下所有旧批次队列与重试队列。
3. 新批次直接覆盖旧批次，不再优先消费历史 pending batch。

## 5. 验证

当前相关改动已通过以下验证：

```bash
python -m compileall src/link_scraper/modules/brandmeister/services/cluster_service.py src/link_scraper/modules/brandmeister/services/talkgroup_service.py src/link_scraper/modules/brandmeister/repositories/brandmeister_redis_repository.py tests/test_brandmeister_module.py
python -m unittest tests.test_brandmeister_module
```
