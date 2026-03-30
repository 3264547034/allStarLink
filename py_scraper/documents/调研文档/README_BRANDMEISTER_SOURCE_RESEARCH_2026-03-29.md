# BrandMeister 数据源调研报告

更新时间：

- 2026-03-29
- 2026-03-29（补充 Playwright 实测校验）

调研方式：

- 参考项目内 `AREDN` 调研文档结构，对 `BrandMeister` 官网公开页面、帮助文档、新闻页以及公开可访问接口进行梳理
- 重点验证哪些数据源通过 `Playwright` 抓取，哪些数据源通过 `HTTP API` 抓取
- 对能够确认的接口字段，补充字段含义说明；对只能从页面行为侧确认、但缺少稳定公开文档的部分，明确标注为“待 Playwright 二次确认”

已确认/采用的公开线索：

- [BrandMeister Last Heard](https://brandmeister.network/?page=lh)
- [BrandMeister Repeaters](https://brandmeister.network/?page=repeaters)
- [BrandMeister Hotspots](https://brandmeister.network/?page=hotspots)
- [BrandMeister Masters](https://brandmeister.network/?page=masters)
- [BrandMeister Hoseline](https://hose.brandmeister.network/)
- [BrandMeister Help - API Keys](https://help.brandmeister.network/en/support/solutions/articles/69000833909-api-keys)
- [BrandMeister News - API V2](https://news.brandmeister.network/api-v2/)
- [BrandMeister API - TalkGroup Groups](https://api.brandmeister.network/v1.0/groups/)
- [BrandMeister API - TalkGroup V2](https://api.brandmeister.network/v2/talkgroup)

## 1. 调研结论摘要

本次调研确认，`BrandMeister` 公开可抓取的数据源主要分为以下几类：

1. 实时/近实时通联数据
2. 中继与热点设备目录数据
3. Master 基础设施数据
4. TalkGroup 目录数据
5. 语音流实时元数据

这些公开数据足以支持构建：

- `DMR ID / 设备` 主档
- `TalkGroup` 主档
- `Last Heard` 时序事件库
- `Master -> Device` 基础设施视图
- 热点/中继地理分布图
- 活跃 TG、活跃设备、活跃区域排行榜

但当前未确认存在完全匿名、稳定公开、且官方完整文档化的以下能力：

- 完整的、无需鉴权的写接口
- 全量公开的用户配置接口
- 官方稳定文档化的 `Hoseline WebSocket` 消息结构
- 所有前端页面背后请求的正式字段定义

基于公开网页与公开接口层面，`BrandMeister` 可归纳为：

- 通联事件数据源
- 设备目录数据源
- TalkGroup 目录数据源
- 主服务器状态数据源
- 实时流元数据源

在未经鉴权前提下，不对应“用户私有配置中心”或“全功能控制接口”。

## 1.1 核心概念与关系

### 1.1.1 device 是什么

- `device` 是 BrandMeister 网络中的设备实体，也是统一主档层面的“节点”抽象
- 一个 `device` 通常有唯一的 `DMR ID`
- 当前公开接口也采用 `device` 命名：`/v2/device/<DMR_ID>`
- 在实现层面，“节点”和“设备”可视为同一个核心实体

### 1.1.2 节点类型介绍

当前公开页面可明确识别的节点类型至少包括：

1. `repeater`
2. `hotspot`
3. `terminal`

#### repeater

- 中继节点
- 目标是为一定区域提供无线覆盖
- 通常具备明确的 `TX / RX / Color Code / Firmware / Master`
- 更偏公共基础设施

#### hotspot

- 个人热点节点
- 目标是把个人手台或小范围射频接入 BrandMeister
- 同样具备 `TX / RX / Color Code / Firmware / Master`
- 与 `repeater` 的主要区别不在字段，而在覆盖规模、部署用途和公共性
- 更偏个人接入网关

#### terminal

- 终端型节点
- 代表终端本体或终端代理直接接入 BrandMeister
- 当前页面样本可见类型包括：
- `Hytera HyTalk/RoIP`
- `Open DMR Terminal`
- 字段更偏 `Call / Type / Agent / Master`
- 不与 `hotspot` 合并描述

### 1.1.3 talkgroup 是什么

- `talkgroup` 是逻辑通话组，不是设备
- 可以理解为 DMR 网络中的“组频道”或“组会话目标”
- 用户或设备发起语音时，流量会被送往某个 `talkgroup`
- 一个 `talkgroup` 可以被很多 `device` 共同使用

### 1.1.4 master 是什么

- `master` 是 BrandMeister 的主服务器节点
- 它是网络基础设施，不是设备呼号，也不是 TalkGroup
- `device` 会连接到某一个 `master`
- `master` 负责承载设备接入、转发和路由

### 1.1.5 device、master、talkgroup 三者关系

这三者不是 `1:1:1` 关系。

#### device 与 master

- 在某一时刻，一个 `device` 通常连接到一个 `master`
- 一个 `master` 会承载很多 `device`
- 因此当前态更接近 `多 device -> 1 master`
- 从历史维度看，同一设备也可能切换 `master`

#### device 与 talkgroup

- 一个 `device` 可以承载、订阅或活跃于多个 `talkgroup`
- 一个 `talkgroup` 也可以同时被很多 `device` 使用
- 因此这是标准的 `多对多`

#### master 与 talkgroup

- 公开页面与接口中未体现为直接主关系
- 更准确的路径是 `device -> master` 与 `device -> talkgroup`
- 即：`master` 通过其下挂 `device` 间接承载相关 `talkgroup` 流量

#### 图关系表达

```text
BMDevice --CONNECTED_TO--> BMMaster
BMDevice --STATIC_SUBSCRIBED_TO--> BMTalkGroup
BMDevice --DYNAMIC_SUBSCRIBED_TO--> BMTalkGroup
BMDevice --TIMED_SUBSCRIBED_TO--> BMTalkGroup
BMDevice --ACTIVE_ON--> BMTalkGroup
```

说明：

- `device -> device` 直连关系目前没有像 AllStarLink 那样的稳定公开邻接数据源
- 若后续构造 `device -> device`，其语义更接近“同一 TG 共现”的推断关系，而不是物理直连关系

## 2. 已确认的官方公开页面

## 2.1 Last Heard 页面

页面：

- [BrandMeister Last Heard](https://brandmeister.network/?page=lh)

页面特征：

- 公开可访问，无需登录
- 展示近实时通联记录
- 可通过 `Playwright` 抓 DOM，也可监听其背后的 `XHR/fetch`
- 该页面可形成“通联事件流”公开数据来源

可抓取的数据范围：

- 时间戳
- 源呼号 / 源 DMR ID
- 目标 TalkGroup / 私呼目标
- 时隙 `TS`
- 呼叫类型
- 来源设备或中继
- 所属 master / 区域信息

建模价值：

- 形成 `last_heard_event` 事件表
- 统计活跃 TG、活跃设备、活跃国家/区域
- 做时间序列、日活、峰值、热门路由分析

## 2.2 Repeaters 页面

页面：

- [BrandMeister Repeaters](https://brandmeister.network/?page=repeaters)

页面特征：

- 公开可访问，无需登录
- 提供中继设备目录与检索入口
- 可作为中继主档入口页
- 可通过 `Playwright` 抓搜索、分页、详情页跳转请求

可抓取的数据范围：

- 中继 DMR ID
- 呼号
- 位置/国家/区域
- 在线状态
- 当前连接 master
- 详情页链接

建模价值：

- 形成中继设备目录
- 形成 `repeater -> master` 归属关系
- 结合 `Last Heard` 做“设备静态画像 + 动态活跃画像”

## 2.3 Hotspots 页面

页面：

- [BrandMeister Hotspots](https://brandmeister.network/?page=hotspots)

页面特征：

- 公开可访问，无需登录
- 与 `Repeaters` 类似，但对象偏向个人热点设备
- 对应个人热点类节点数据源

可抓取的数据范围：

- 热点 DMR ID
- 呼号
- 国家/区域
- 在线状态
- 连接 master
- 详情页入口

建模价值：

- 构建设备类型为 `hotspot` 的节点主档
- 与中继分层统计设备分布和活跃度

## 2.4 Terminals 页面

页面：

- [BrandMeister Terminals](https://brandmeister.network/?page=terminals)

页面特征：

- 公开可访问，无需登录
- 展示终端型节点目录
- 字段形态明显区别于 `Repeaters` / `Hotspots`
- 对应 `terminal` 类型节点主档入口

可抓取的数据范围：

- 终端 DMR ID
- 呼号或显示名
- 终端类型
- 终端 agent / 客户端标识
- 当前连接 master

建模价值：

- 构建设备类型为 `terminal` 的节点主档
- 与 `repeater`、`hotspot` 分层管理不同节点类型
- 补充 `master -> terminal` 关系

## 2.5 Masters 页面

页面：

- [BrandMeister Masters](https://brandmeister.network/?page=masters)

页面特征：

- 公开可访问，无需登录
- 提供 BrandMeister 各主服务器信息
- 是基础设施层的重要公开目录

可抓取的数据范围：

- master 名称
- 国家/区域
- 在线状态
- 负载或连接数类概览字段
- 详情入口或关联设备数

建模价值：

- 构建 master 维表
- 做区域覆盖和负载分布分析
- 与 repeater/hotspot 关系拼接成基础设施视图

## 2.6 Hoseline 页面

页面：

- [BrandMeister Hoseline](https://hose.brandmeister.network/)

页面特征：

- 公开可访问
- 偏实时流展示
- 可能存在 `WebSocket` 或轮询类实时请求
- 以 `Playwright` 网络监听为主，静态 DOM 信息有限

可抓取的数据范围：

- 当前活动会话
- 发起时间
- 源 DMR ID
- 目标 TG / 私呼对象
- 会话时长
- 音频流地址或流标识（如前端公开暴露）

建模价值：

- 补充实时流元数据
- 构建更细颗粒度的“正在发生”视图

说明：

- `Hoseline` 的具体消息结构，本次仅确认其对应实时流元数据来源
- 精确字段需通过 `Playwright` 监听 `WebSocket` / `fetch` 后进一步确认

## 3. 已确认的公开 API

补充说明：

- 以下接口状态已于 `2026-03-29` 用 `Playwright` 做在线实测
- 报告早期引用的一部分 `v1.0` 接口当前已失效，但其页面能力仍可通过 `v2` 接口或前端实时数据流获得
- 抓取实现依据本节中标注“当前可用”的接口

## 3.1 TalkGroup 目录接口

当前状态：

- `v1.0/groups/` 已失效
- `v2/talkgroup` 当前可用

接口：

- [https://api.brandmeister.network/v1.0/groups/](https://api.brandmeister.network/v1.0/groups/)
- [https://api.brandmeister.network/v2/talkgroup](https://api.brandmeister.network/v2/talkgroup)

接口特征：

- `v1.0/groups/` 当前访问返回 `404 Not Found`
- `v2/talkgroup` 公开可访问、无需登录
- `v2/talkgroup` 返回 `TalkGroup ID -> 名称` 的 JSON 字典
- 对应 `TalkGroup` 目录基础数据源

可抓取的数据：

- TalkGroup 编号
- 名称
- `v2` 直接可拿到的主要是编号与名称映射
- 更细的区域 / 国家归属、说明 / 标签，需结合页面或其他数据源补充

字段说明（`v1.0/groups/` 历史线索）：

- `id`
  - TalkGroup 编号
- `callsign`
  - TalkGroup 展示名或缩写名
- `name`
  - TalkGroup 全称
- `country`
  - 国家名称
- `code`
  - 国家代码或区域代码
- `region`
  - 区域、省州或大区
- `district`
  - 更细粒度的地区归属
- `city`
  - 城市
- `description`
  - 说明字段，可用于标识 TG 用途

说明：

- `v1.0/groups/` 是调研阶段确认到的旧接口线索，但当前线上已不可用
- `v2/talkgroup` 的实际返回结构更简单，当前确认格式为：
- `{"91":"World-wide","93":"North America","204":"Nederland"}`
- 当系统只使用 `tg_id` 与 `name` 时，`v2/talkgroup` 可直接提供对应映射
- 更丰富的 TG 元数据未在当前 `v2` 返回中体现

JSON 样例（当前实测）：

```json
{
  "91": "World-wide",
  "93": "North America",
  "204": "Nederland"
}
```

字段含义：

- JSON `key`
  - `talkgroup` 编号
  - 对应 `tg_id`
- JSON `value`
  - `talkgroup` 显示名或名称
  - 对应 `name`

## 3.2 Device 基础信息接口（替代旧 Repeater 接口）

当前状态：

- `v1.0/repeater/?action=get&q=<DMR_ID>` 已失效
- `v2/device/<DMR_ID>` 当前可用

接口：

- `https://api.brandmeister.network/v1.0/repeater/?action=get&q=<DMR_ID>`
- `https://api.brandmeister.network/v2/device/<DMR_ID>`

接口特征：

- `v1` 路径在样本 `DMR ID=202003` 实测时返回 `404 Not Found`
- `v2/device/<DMR_ID>` 可被设备详情页直接调用
- 对应按单个 `DMR ID` 拉取设备基础信息
- 对应中继/热点详情页的结构化补充

可抓取的数据：

- 设备 ID
- 呼号
- 设备类型
- 当前 master
- 在线状态
- 地理位置
- sysop 或维护者线索

字段说明：

- `id`
  - 设备 DMR ID
- `callsign`
  - 设备呼号
- `hardware`
  - 设备硬件或设备类别
- `lastKnownMaster`
  - 最近或当前接入的 master
- `status`
  - 设备在线状态
- `txFrequency`
  - 发射频率
- `rxFrequency`
  - 接收频率
- `colorCode`
  - DMR 颜色码
- `latitude`
  - 纬度
- `longitude`
  - 经度
- `city`
  - 城市
- `country`
  - 国家
- `sysops`
  - 运维者/管理员列表

说明：

- 上述字段语义已通过设备详情页 `/?page=device&id=<DMR_ID>` 的可见内容得到部分交叉验证
- 当前线上设备详情页会实际请求 `https://api.brandmeister.network/v2/device/<DMR_ID>`
- `action=get` 旧路径不再对应当前线上可用入口

JSON 样例（样本 `DMR_ID=202003`）：

```json
{
  "id": 202003,
  "callsign": "SW8V",
  "linkname": "MMDVM Host",
  "hardware": "MMDVM",
  "firmware": "20240210_PS4",
  "tx": "439.4250",
  "rx": "431.8250",
  "colorcode": 1,
  "status": 3,
  "lastKnownMaster": 2022,
  "lat": 39.59391,
  "lng": 19.82117,
  "city": "Corfu,JM99wn",
  "website": "http://www.sz8cfu.gr",
  "pep": 25,
  "agl": 270,
  "priorityDescription": "SW8V  DMR REPEATER  SZ8CFU",
  "description": null,
  "created_at": "2022-07-19T15:59:26.000000Z",
  "updated_at": "2024-11-25T18:07:09.000000Z",
  "last_seen": "2026-03-29 13:08:30",
  "permissions": [
    {
      "id": 81657,
      "model_type": "App\\Models\\v2\\Device",
      "model_id": 202003,
      "Name": "DEVICE_READ",
      "username": "SY8PEK"
    }
  ],
  "statusText": "Both Slots Linked"
}
```

字段含义补充：

- `id`
  - 设备 `DMR ID`
- `callsign`
  - 设备呼号或显示呼号
- `linkname`
  - 链路名称或设备在网络侧的接入名称
  - 样本中常见如 `MMDVM Host`
- `hardware`
  - 设备硬件类别
- `firmware`
  - 固件版本
- `tx`
  - 发射频率
- `rx`
  - 接收频率
- `colorcode`
  - DMR 颜色码
- `status`
  - 状态数值码
  - 语义需结合 `statusText` 一并理解
- `lastKnownMaster`
  - 最近或当前连接的 `master`
  - 样本值为 `2022`，页面展示通常为 `BM2022`
- `lat`
  - 纬度
- `lng`
  - 经度
- `city`
  - 城市或位置描述
- `website`
  - 设备公开网站
- `pep`
  - 发射功率线索
  - 具体单位语义未见官方稳定文档
- `agl`
  - 天线相对地面高度线索
  - 样本页面可见为 `Antenna Height (AGL)`
- `priorityDescription`
  - 页面头部摘要描述
- `description`
  - 设备说明
- `created_at`
  - 记录创建时间
- `updated_at`
  - 记录最近更新时间
- `last_seen`
  - 最近一次被系统看到的时间
- `permissions`
  - 有权限访问或管理该设备的用户列表
  - 可作为 `sysop/owner` 线索
- `permissions[].id`
  - 权限记录 ID
- `permissions[].model_type`
  - 权限关联对象类型
- `permissions[].model_id`
  - 关联对象 ID
- `permissions[].Name`
  - 权限名称，如 `DEVICE_READ`
- `permissions[].username`
  - 用户名或运维者标识
- `statusText`
  - 状态的人类可读说明

## 3.3 Device Profile 接口（替代旧 Repeater Profile 接口）

当前状态：

- `v1.0/repeater/?action=profile&q=<DMR_ID>` 已失效
- `v2/device/<DMR_ID>/profile` 当前可用

接口：

- `https://api.brandmeister.network/v1.0/repeater/?action=profile&q=<DMR_ID>`
- `https://api.brandmeister.network/v2/device/<DMR_ID>/profile`

接口特征：

- `v1` 路径在样本 `DMR ID=202003` 实测时返回 `404 Not Found`
- `v2/device/<DMR_ID>/profile` 由设备详情页直接调用
- 更偏“设备画像/配置”视图
- 对应静态组和槽位配置类信息
- 常用于中继或热点详情补充

可抓取的数据：

- 静态 TalkGroup 列表
- 槽位配置
- AP/热点模式补充信息
- 最后活动时间
- 更细粒度的设备配置摘要

字段说明：

- `staticSubscriptions`
  - 静态订阅的 TalkGroup 列表
- `slot1`
  - 时隙 1 的配置摘要
- `slot2`
  - 时隙 2 的配置摘要
- `dynamicSubscriptions`
  - 动态订阅列表
- `lastSeen`
  - 最近一次被系统看到的时间
- `remarks`
  - 备注说明

说明：

- 该接口字段在公开官方文档中未见完整固定定义
- 这里给出的是字段语义整理，不对应固定强约束定义
- 当前线上设备详情页可见内容已经能证明这类画像信息仍然存在，只是接口入口从 `v1` 切换到了 `v2`

JSON 样例（样本 `DMR_ID=208068`）：

```json
{
  "blockedGroups": [],
  "dynamicSubscriptions": [],
  "clusters": [],
  "staticSubscriptions": [
    {
      "talkgroup": "208101",
      "slot": "0",
      "repeaterid": "208068"
    }
  ],
  "timedSubscriptions": [
    {
      "recordid": 66427,
      "repeaterid": 208068,
      "talkgroup": 208,
      "slot": 0,
      "data": {
        "startDate": 1746050400,
        "endDate": 1780178400,
        "monday": 0,
        "tuesday": 0,
        "wednesday": 0,
        "thursday": 0,
        "friday": 1,
        "saturday": 0,
        "sunday": 0,
        "start": 68400,
        "stop": 79200
      }
    }
  ]
}
```

字段含义补充：

- `blockedGroups`
  - 被显式屏蔽的 `talkgroup` 列表
- `dynamicSubscriptions`
  - 动态订阅的 `talkgroup` 列表
- `clusters`
  - 集群或聚合配置
  - 当前公开语义不够稳定
- `staticSubscriptions`
  - 静态订阅组
  - 表示设备长期固定承载的 `talkgroup`
- `staticSubscriptions[].talkgroup`
  - 被静态订阅的 `talkgroup` 编号
- `staticSubscriptions[].slot`
  - 所属槽位
  - 当前样本中出现 `0`
- `staticSubscriptions[].repeaterid`
  - 设备 `DMR ID`
- `timedSubscriptions`
  - 定时订阅组
  - 表示某个 `talkgroup` 仅在特定日期范围和时间窗口启用
- `timedSubscriptions[].recordid`
  - 定时规则记录 ID
- `timedSubscriptions[].repeaterid`
  - 设备 `DMR ID`
- `timedSubscriptions[].talkgroup`
  - 目标 `talkgroup`
- `timedSubscriptions[].slot`
  - 所属槽位
- `timedSubscriptions[].data.startDate`
  - 规则生效开始日期，Unix 时间戳
- `timedSubscriptions[].data.endDate`
  - 规则生效结束日期，Unix 时间戳
- `timedSubscriptions[].data.monday` ~ `sunday`
  - 每周生效日标记，`1` 表示启用，`0` 表示不启用
- `timedSubscriptions[].data.start`
  - 当天开始时间，单位为当天第几秒
- `timedSubscriptions[].data.stop`
  - 当天结束时间，单位为当天第几秒

关系语义说明：

- `staticSubscriptions` / `dynamicSubscriptions` / `timedSubscriptions` 本质上都在描述 `device -> talkgroup` 关系
- `v2/device/<DMR_ID>` 描述的是 `device` 本体
- `v2/device/<DMR_ID>/profile` 描述的是该 `device` 的组配置画像

## 3.4 API V2 线索

来源：

- [BrandMeister News - API V2](https://news.brandmeister.network/api-v2/)

结论：

- 官方新闻页确认 `API V2` 存在
- 结合 `Playwright` 实测，至少以下匿名接口当前可用：
- `https://api.brandmeister.network/v2/talkgroup`
- `https://api.brandmeister.network/v2/device/<DMR_ID>`
- `https://api.brandmeister.network/v2/device/<DMR_ID>/profile`
- `API V2` 对应当前公开抓取的主要接口来源
- 其完整接口目录仍未公开成体系文档，字段与路径仍以页面真实请求和样本实抓结果为准

## 4. 鉴权接口与匿名抓取边界

已确认信息：

- BrandMeister 存在 `API Keys`
- 某些接口面向已注册用户或设备管理员开放
- 这类接口通常涉及设备配置、静态组写操作、动态组控制、路由控制等

来源：

- [BrandMeister Help - API Keys](https://help.brandmeister.network/en/support/solutions/articles/69000833909-api-keys)

建模边界：

- 将这类接口视为“授权控制接口”
- 不纳入匿名公共爬虫核心数据源
- 若后续产品涉及“设备控制”能力，则对应独立的鉴权层和授权边界

## 5. 数据建模

基于本次调研，可拆成以下几类实体：

### 5.1 talkgroup

字段：

- `tg_id`
- `name`
- `callsign`
- `country`
- `region`
- `city`
- `description`
- `source_url`
- `fetched_at`

### 5.2 bm_device

字段：

- `dmr_id`
- `device_type`
- `callsign`
- `hardware`
- `status`
- `master`
- `tx_frequency`
- `rx_frequency`
- `color_code`
- `latitude`
- `longitude`
- `city`
- `country`
- `detail_url`
- `source_url`
- `fetched_at`

说明：

- `device_type` 包括 `repeater`、`hotspot`、`terminal`

### 5.2.1 bm_device_master_relation

字段：

- `dmr_id`
- `master_name`
- `observed_at`
- `batch_no`
- `source_url`

说明：

- 表达 `device -> master` 的当前归属关系
- 当前态通常是“多个 device 连接一个 master”

### 5.2.2 bm_device_talkgroup_relation

字段：

- `dmr_id`
- `tg_id`
- `relation_type`
- `slot`
- `schedule_json`
- `observed_at`
- `batch_no`
- `source_url`

说明：

- 表达 `device -> talkgroup` 关系
- `relation_type` 包括：
- `static`
- `dynamic`
- `timed`
- `active`

### 5.3 bm_last_heard_event

字段：

- `event_time`
- `source_dmr_id`
- `source_callsign`
- `target_type`
- `target_id`
- `target_name`
- `timeslot`
- `call_type`
- `master`
- `duration_seconds`
- `source_url`
- `fetched_at`

### 5.4 bm_master

字段：

- `master_name`
- `region`
- `country`
- `status`
- `load_value`
- `linked_device_count`
- `source_url`
- `fetched_at`

### 5.5 bm_stream_event

字段：

- `stream_id`
- `start_time`
- `source_dmr_id`
- `target_id`
- `target_type`
- `duration_seconds`
- `media_url`
- `source_url`
- `fetched_at`

## 6. 抓取顺序

第一层：

1. `Last Heard`
2. `Repeaters`
3. `Hotspots`
4. `Masters`

第二层：

1. `groups/`
2. `repeater?action=get`
3. `repeater?action=profile`

第三层：

1. `Hoseline` 实时流元数据
2. 页面背后的隐藏 `XHR/WS`

对应关系：

- 第一层页面对应基础数据面
- 第二层接口对应结构化补充
- 第三层数据源对应更高的不确定性与实现复杂度

## 7. Playwright 调研与实现步骤

步骤分为两部分：

### 7.1 第一步：页面级抓取

目标：

- 验证表格列
- 验证分页/筛选方式
- 验证详情页 URL 规则

执行内容：

- 打开 `Last Heard`
- 打开 `Repeaters`
- 打开 `Hotspots`
- 打开 `Masters`
- 记录页面中的表头、链接、分页参数

### 7.2 第二步：网络级抓取

目标：

- 找到前端真实使用的 `XHR/fetch/WebSocket`
- 提取真实 JSON 结构
- 为每个接口生成字段映射

执行内容：

- 用 `Playwright` 监听 `request` / `response`
- 对 `Hoseline` 额外监听 `WebSocket`
- 对详情页记录请求 URL、请求参数、响应样例

## 8. 最终结论

`BrandMeister` 对应一个公开可抓取的 `DMR` 生态数据源，可沉淀的数据包括：

- 通联事件
- 设备目录
- TalkGroup 目录
- Master 基础设施
- 实时流元数据

当前工程实现可归纳为：

1. 先抓公开 HTML 页面，拿到稳定高价值数据
2. 再补 `groups/` 与 `repeater` 相关接口
3. 最后用 `Playwright` 深挖 `Hoseline` 与前端隐藏请求

如果后续要进入“设备配置/控制”方向，再单独引入 `API key` 授权接口，而不是把它们混进匿名抓取链路。
