# allstarlink-frontend 增量重构清单

## 1. 文档目的

本文档用于指导现有前端项目 `D:\Tools\code\allStarLink\allstarlink-frontend` 的增量重构。

约束如下：

1. 不新建 React 项目。
2. 保留现有 `Vue 3 + Vite + Element Plus + Pinia` 技术栈。
3. 以“先对齐后端接口、再收敛页面边界、最后补体验和可维护性”为顺序推进。
4. 当前重构目标不是重写视觉层，而是让现有前端能稳定承接新后端能力。

---

## 2. 当前现状

### 2.1 当前项目结构

当前前端仍是典型的单仓式 Vue 项目，主要目录如下：

```text
allstarlink-frontend/
├─ src/
│  ├─ api/
│  ├─ components/
│  ├─ composables/
│  ├─ router/
│  ├─ store/
│  ├─ stores/
│  ├─ styles/
│  ├─ utils/
│  └─ views/
```

### 2.2 当前主要问题

基于现有代码，前端存在以下结构性问题：

1. API 层仍绑定旧接口协议，默认使用 `/api/nodes/*`、`/api/stats/*`。
2. 响应拦截器假设成功码为 `200`，与新接口文档中的 `"0"` 不一致。
3. 页面仍以 AllStarLink 单数据源视角组织，不支持三数据源分源查询。
4. 节点列表、详情、地图、统计混用了旧字段模型，如 `owner`、`affiliationType`、`nodeRank`、`activityRate24h`、`isActive`。
5. `views`、`components`、`composables` 之间边界不清，页面直接依赖旧业务字段。
6. 地图模块依赖旧缓存接口和全量地图节点加载策略，不适合直接迁移到新后端。
7. `src/api/nodeApi.js` 与 `src/utils/api.js` 两套 API 封装并存，职责重复。
8. `DashboardView.vue` 同时承载首页卡片、统计图、地图、列表、详情弹窗，页面耦合过重。
9. `NodesView.vue` 与 `NodeListTable.vue` 都在做列表能力，存在重复实现。
10. 统计页仍包含模拟数据逻辑，不能作为真实业务页面使用。

---

## 3. 重构目标

本轮建议聚焦以下目标：

1. 让前端能够对接新后端节点基础查询接口。
2. 将页面从“AllStarLink 单源仪表盘”调整为“多数据源节点查询平台”。
3. 先完成“节点查询页”闭环，再逐步恢复地图、统计、数据源总览。
4. 清理重复 API 封装和重复页面实现。
5. 为后续接入 `/v1/map`、`/v1/stats`、`/v1/datasources` 预留稳定结构。

---

## 4. 重构范围

### 4.1 本轮必须完成

1. API 层统一。
2. 节点列表页按数据源拆分查询能力。
3. 节点详情请求逻辑改为按数据源分发。
4. 页面路由和导航文案去 AllStarLink 单源化。
5. 旧字段适配层建立。
6. 首页和统计页先降级，避免继续依赖未落地接口。

### 4.2 本轮可延后

1. 地图高性能重做。
2. 趋势分析和复杂统计图。
3. 节点画像。
4. 拓扑分析。
5. 运维页和同步状态页。

---

## 5. 分阶段重构清单

## 5.1 阶段 A：接口适配收口

目标：把前端从旧接口体系切到新接口体系，并消除 API 重复封装。

### A.1 API 文件收敛

1. 保留一套 API 封装入口，建议保留 `src/api/`，逐步废弃 `src/utils/api.js`。
2. 新建统一请求基类，例如：
   - `src/api/http.js`
   - `src/api/modules/nodes.js`
   - `src/api/modules/stats.js`
   - `src/api/modules/map.js`
   - `src/api/modules/datasources.js`
3. 响应拦截器兼容两套成功码：
   - 旧后端：`200`
   - 新后端：`"0"`
4. 统一错误处理格式，至少覆盖：
   - 参数错误
   - 资源不存在
   - 服务异常

### A.2 节点接口拆分

将原来的统一节点接口拆成按数据源调用：

1. `GET /api/v1/nodes/allstarlink`
2. `GET /api/v1/nodes/allstarlink/{nodeType}/{nodeId}`
3. `GET /api/v1/nodes/aredn`
4. `GET /api/v1/nodes/aredn/{name}`
5. `GET /api/v1/nodes/brandmeister`
6. `GET /api/v1/nodes/brandmeister/{deviceType}/{nodeId}`

### A.3 参数适配

1. 统一分页参数为 `pageNo`、`pageSize`，停止继续透传 `current`、`size`。
2. 公共筛选统一支持：
   - `keyword`
   - `country`
   - `city`
   - `hasValidLocation`
3. 来源专属筛选按接口文档拆分：
   - AllStarLink：`nodeType`、`active`、`bridge`
   - AREDN：`online`、`rfStatus`、`meshSupernode`
   - BrandMeister：`deviceType`、`online`、`masterId`

### A.4 详情路径适配

1. AllStarLink 详情必须同时传 `nodeType` 和 `nodeId`。
2. AREDN 详情必须使用 `name` 且做 URL 编码。
3. BrandMeister 详情必须同时传 `deviceType` 和 `nodeId`。

---

## 5.2 阶段 B：字段模型收敛

目标：把页面从旧的 AllStarLink 字段模型切换到“公共字段 + 来源扩展字段”模式。

### B.1 建立前端展示适配层

建议新建：

```text
src/adapters/
├─ nodeSummaryAdapter.js
├─ nodeDetailAdapter.js
└─ mapPointAdapter.js
```

### B.2 页面统一字段

列表和详情页面统一消费以下公共字段：

1. `source`
2. `sourceNodeId`
3. `name`
4. `callsign`
5. `country`
6. `city`
7. `latitude`
8. `longitude`
9. `onlineStatus`
10. `lastSeen`
11. `updateTime`

### B.3 清理旧字段直绑

下列字段不能再作为页面公共字段直接依赖：

1. `owner`
2. `affiliation`
3. `affiliationType`
4. `nodeRank`
5. `activityRate24h`
6. `isActive`
7. `firstSeenAt`
8. `mobilityType`

处理原则：

1. 若字段只存在于 AllStarLink，则放入 AllStarLink 专属列或详情分组。
2. 若字段不存在于其他来源，不允许作为全局统一列表列。
3. 状态统一映射为页面级 `onlineStatus`。

---

## 5.3 阶段 C：节点查询页闭环

目标：先把“节点列表 + 筛选 + 详情”做成一期最小闭环。

### C.1 路由收敛

建议路由调整如下：

1. `/` 进入总览页或跳转到 `/nodes`
2. `/nodes` 作为一期主页面
3. `/stats` 暂时降级为占位页
4. 后续增加：
   - `/map`
   - `/datasources`

### C.2 节点页拆分

建议将当前节点能力按以下组件拆分：

```text
src/views/nodes/
├─ NodesPage.vue

src/components/nodes/
├─ NodeSourceTabs.vue
├─ NodeFilterForm.vue
├─ NodeTable.vue
├─ NodeDetailDialog.vue
└─ NodeEmptyState.vue
```

### C.3 节点页必须完成的改造

1. 增加数据源切换 Tab。
2. 查询表单按数据源动态变化。
3. 表格列按数据源动态切换。
4. 详情弹窗按数据源分组展示字段。
5. 列表行保留最小定位能力，但不要依赖地图页存在。
6. 统一空状态、加载状态、错误状态。

### C.4 现有文件处理建议

1. `src/components/NodeListTable.vue`
   - 保留，但拆成更纯的表格组件。
   - 去掉旧 AllStarLink 专属字段的默认耦合。
2. `src/views/NodesView.vue`
   - 作为新节点页入口。
   - 不再本地二次过滤分页结果，应以后端筛选为主。
3. `src/views/DashboardView.vue`
   - 去掉对节点列表的主承载职责。
4. `src/utils/api.js`
   - 标记废弃，迁移后删除。

---

## 5.4 阶段 D：首页、统计、地图降级与恢复

目标：避免前端继续展示依赖未完备后端接口的伪闭环页面。

### D.1 首页处理

当前首页问题：

1. 文案仍是 AllStarLink 单源首页。
2. 强依赖旧统计和地图接口。
3. 节点列表和详情弹窗混挂在首页中。

建议改造：

1. 首页改成平台总览入口页。
2. 仅保留可稳定落地的信息卡片。
3. 节点列表从首页移除。
4. 地图块改为占位卡片，待新地图接口稳定后恢复。

### D.2 统计页处理

当前统计页存在模拟趋势数据，不应继续作为正式页面。

建议：

1. 先降级为“建设中”页面。
2. 待后端补齐后再恢复：
   - 分布统计接口
   - 趋势统计接口
   - 可筛选总览接口

### D.3 地图页处理

当前地图依赖：

1. `/api/nodes/map/bounds`
2. `/api/nodes/cache/index`
3. `/api/nodes/cache/zoom/{zoomLevel}`
4. `/api/nodes/cache/map/all`

新后端当前并不与这套接口完全对齐。

建议：

1. 本轮不继续扩写现有地图逻辑。
2. 先把地图能力从首页中解耦。
3. 后续单独重构为独立页面。
4. 地图接入新后端时优先使用 `/v1/map/bounds`，不要继续绑定旧缓存接口协议。

---

## 5.5 阶段 E：工程结构整理

目标：在不推翻现有 Vue 项目的前提下，让目录更清晰。

### E.1 推荐目录形态

```text
src/
├─ api/
│  ├─ http.js
│  └─ modules/
├─ adapters/
├─ components/
│  ├─ common/
│  ├─ nodes/
│  ├─ stats/
│  └─ map/
├─ composables/
├─ router/
├─ stores/
├─ styles/
├─ views/
│  ├─ dashboard/
│  ├─ nodes/
│  ├─ stats/
│  ├─ map/
│  └─ datasource/
└─ utils/
```

### E.2 必做整理项

1. 统一使用 `stores/`，清理 `store/` 与 `stores/` 并存。
2. `components` 按业务域分目录。
3. `views` 不再存放过重的业务逻辑。
4. `composables` 只保留跨组件复用逻辑。
5. 把页面字段映射逻辑从组件中搬到 `adapters/`。

---

## 6. 按文件维度的改造清单

## 6.1 高优先级文件

1. `src/api/nodeApi.js`
   - 重写为新接口适配层。
   - 去掉旧路径硬编码。
2. `src/utils/api.js`
   - 停止新增调用。
   - 迁移完成后删除。
3. `src/components/NodeListTable.vue`
   - 改造成数据源感知表格。
4. `src/views/NodesView.vue`
   - 改造成节点查询主页面。
5. `src/views/DashboardView.vue`
   - 从“大而全页面”收缩成总览页。
6. `src/router/index.js`
   - 调整路由结构和页面入口。

## 6.2 中优先级文件

1. `src/composables/useStats.js`
   - 去除对旧分布接口和旧统计字段的强依赖。
2. `src/components/StatsChart.vue`
   - 改成可降级组件。
3. `src/views/StatsView.vue`
   - 移除模拟数据逻辑。
4. `src/stores/mapStore.js`
   - 拆分地图状态和统计状态，避免一个 store 混装。

## 6.3 后续阶段文件

1. `src/composables/useMap.js`
2. `src/components/MapContainer.vue`
3. `src/components/NodeMap.vue`
4. `src/components/Amap.vue`

这些文件建议在地图接口稳定后再集中处理。

---

## 7. 与后端接口的联动要求

前端节点页一期最少依赖以下接口：

1. `GET /api/v1/nodes/allstarlink`
2. `GET /api/v1/nodes/allstarlink/{nodeType}/{nodeId}`
3. `GET /api/v1/nodes/aredn`
4. `GET /api/v1/nodes/aredn/{name}`
5. `GET /api/v1/nodes/brandmeister`
6. `GET /api/v1/nodes/brandmeister/{deviceType}/{nodeId}`

前端后续页面恢复还需要后端补齐：

1. 统计分布接口
2. 趋势统计接口
3. 数据源总览接口的稳定字段定义
4. 地图边界查询接口文档和字段约定

---

## 8. 验收标准

### 8.1 一期验收

1. 节点页可按三数据源独立分页查询。
2. 节点页可按三数据源查看详情。
3. 前端不再依赖旧的单一 AllStarLink 字段集完成主展示。
4. API 层只保留一套主调用入口。
5. 首页、统计页不会展示与真实后端不一致的模拟业务结果。

### 8.2 工程验收

1. `src/utils/api.js` 不再被业务页面直接依赖。
2. 页面组件和 API 调用关系清晰。
3. 同一页面不再同时承担列表、地图、统计、详情全部职责。
4. 新增页面逻辑优先落在 `views + components + api + adapters` 的清晰边界内。

---

## 9. 建议执行顺序

建议按以下顺序推进：

1. API 层统一与响应码兼容。
2. 节点页闭环改造。
3. 首页收缩与导航调整。
4. 统计页降级。
5. 地图模块解耦。
6. 后续再补地图、统计、数据源总览页面。

如果需要继续细化，下一步建议输出：

1. 节点页接口映射表
2. 三数据源列表字段对照表
3. 前端组件拆分任务单
