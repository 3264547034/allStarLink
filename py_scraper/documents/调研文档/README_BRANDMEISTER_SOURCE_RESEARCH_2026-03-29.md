# BrandMeister 关键 API 调研笔记

更新时间：

- 2026-03-29
- 2026-03-29（补充 Playwright 实测校验）

本文档只保留当前接入 BrandMeister 第三数据源时最关键的公开 API 描述，聚焦以下接口：

- `https://api.brandmeister.network/v2/device/byMaster/2322`
- `https://api.brandmeister.network/v2/cluster/232010/members`
- `https://api.brandmeister.network/v2/cluster`
- `https://api.brandmeister.network/v2/talkgroup/4000/devices`
- `https://api.brandmeister.network/v2/master`
- `https://api.brandmeister.network/v2/talkgroup`
- `https://api.brandmeister.network/v2/device/208068/profile`
- `https://api.brandmeister.network/v2/device/208068`

## 1. 基本概念

- `device`：BrandMeister 网络中的设备实体，主标识通常是 `DMR ID`
- `master`：BrandMeister 的主服务器节点，承载设备接入与转发
- `talkgroup`：逻辑通话组，不是设备
- `cluster`：一组具有关联关系的节点/资源聚合对象，需通过接口返回结构进一步确认业务语义

## 2. API 总览

### 2.1 在线设备获取方式

BrandMeister 网页中的 `Repeaters`、`Hotspots`、`Terminals` 不是通过普通 REST 列表接口直接加载，而是通过同一个实时消息通道获取：

- `https://api.brandmeister.network/infoService/`

该地址本身是 `Engine.IO / Socket.IO polling` 通道，区分数据类型的关键不在 URL 路径，而在发送的事件名。

#### 2.1.1 Repeaters 在线列表

获取方式：

- 握手：
  - `GET https://api.brandmeister.network/infoService/?EIO=4&transport=polling`
- 建立会话后发送：
  - `POST https://api.brandmeister.network/infoService/?EIO=4&transport=polling&sid=<SID>`
  - body: `42["getList",{}]`

返回口径：

- 返回事件：`list`
- 返回结构：按 `master` 分组的设备集合
- `Repeaters` 页面前端过滤条件：
  - `link < 4`
  - `number != 0`

当前实测：

- 当前在线数量：`7953`

单条样例：

```json
{
  "instance": 2503,
  "banner": "7b6b81f2-3699-45a3-bdbe-a1790349c625",
  "type": "MMDVM Host",
  "number": 250015,
  "name": "UA0LMC",
  "hardware": "MMDVM",
  "firmware": "20240210_PS4",
  "frequency1": 439.2,
  "frequency2": 431.6,
  "color": 1,
  "link": 3,
  "extra": "..."
}
```

字段含义：

- `instance`
  - 当前记录所属实例，通常与 `master` 编号一致
- `banner`
  - 设备实例的内部标识或会话标识
- `type`
  - 接入类型，如 `MMDVM Host`
- `number`
  - 设备 `DMR ID`
- `name`
  - 设备呼号
- `hardware`
  - 硬件类别
- `firmware`
  - 固件版本
- `frequency1`
  - 发射频率
- `frequency2`
  - 接收频率
- `color`
  - DMR 颜色码
- `link`
  - 链接状态码
- `extra`
  - 拼接式扩展文本，内部混合了位置、URL、固件等附加信息，当前不建议直接作为结构化字段使用

`link` 枚举（当前实测）：

- `0` = `Not linked`
- `1` = `Slot 1 linked`
- `2` = `Slot 2 linked`
- `3` = `Slot 1 & 2 linked`
- `4` = `Linked in DMO mode`

#### 2.1.2 Hotspots 在线列表

获取方式：

- 与 `Repeaters` 相同，使用：
  - body: `42["getList",{}]`

返回口径：

- 返回事件：`list`
- 返回结构：按 `master` 分组的设备集合
- `Hotspots` 页面前端过滤条件：
  - `link == 4`
  - `number != 0`

当前实测：

- 当前在线数量：`20723`

单条样例：

```json
{
  "instance": 2503,
  "banner": "efc2d9d3-0000-0000-0000-000000000000",
  "type": "MMDVM Host",
  "number": 2500066,
  "name": "R0SAS",
  "hardware": "MMDVM_MMDVM_HS_Hat",
  "firmware": "20240210_PS4",
  "frequency1": 438.1,
  "frequency2": 438.1,
  "color": 1,
  "link": 4,
  "extra": "..."
}
```

字段含义：

- 字段结构与 `Repeaters` 相同
- 关键区别在于前端仅保留 `link == 4` 的记录，因此这批数据更接近热点设备/DMO 模式设备集合

#### 2.1.3 Terminals 在线列表

获取方式：

- 握手方式与上面相同
- 建立会话后发送：
  - body: `42["getTerminal",{}]`

返回口径：

- 返回事件：`terminal`
- 返回结构：按 `master` 分组的终端设备集合

当前实测：

- 当前在线数量：`436`

单条样例：

```json
{
  "number": 3022368,
  "name": "VE2DJE",
  "type": "Open DMR Terminal",
  "agent": "STFU_0.3.4 Linux x86_64"
}
```

字段含义：

- `number`
  - 终端 `DMR ID`
- `name`
  - 终端名称或呼号
- `type`
  - 终端类型，如 `Open DMR Terminal`
- `agent`
  - 终端客户端或代理标识，常包含软件名、版本和运行平台
- `master`
  - 外层分组中的 `master` 字段表示当前接入的主服务器

说明：

- `infoService` 是网页实时在线列表的真实来源
- 它和 `v2/device/...` 不是同一个口径
- `v2/device/...` 更适合设备主档和详情补充

### 2.2 TalkGroup 字典

接口：

- `https://api.brandmeister.network/v2/talkgroup`

用途：

- 获取 `talkgroup ID -> 名称` 的全量字典

当前实测：

- 返回类型：`JSON Object`
- 当前总量：`1750`

样例：

```json
{
  "91": "World-wide",
  "93": "North America",
  "204": "Nederland",
  "4000": "Disconnect"
}
```

字段含义：

- JSON `key`
  - `talkgroup` 编号
  - 对应 `tg_id`
- JSON `value`
  - `talkgroup` 名称
  - 对应 `name`

### 2.3 TalkGroup 设备列表

接口：

- `https://api.brandmeister.network/v2/talkgroup/4000/devices`

用途：

- 获取指定 TalkGroup 下的设备列表

当前实测：

- `TG_ID=4000`
- `tg_name = Disconnect`
- 返回类型：`JSON Array`
- 当前数量：`226`

样例：

```json
[
  {
    "id": 208054,
    "slot": 0,
    "callsign": "F6ZBC"
  }
]
```

字段含义：

- `id`
  - 设备 `DMR ID`
- `callsign`
  - 设备呼号
- `slot`
  - 设备与 TalkGroup 关系使用的逻辑时隙
  - `1` / `2` 对应标准 DMR 时隙
  - `0` 当前应视为未明确区分时隙的保留值

### 2.4 Device 基础信息

接口：

- `https://api.brandmeister.network/v2/device/208068`

用途：

- 获取单设备的基础信息、当前状态、地理位置和部分公开描述

样例结构：

```json
{
  "id": 208068,
  "callsign": "ON4GDM",
  "linkname": "MMDVM Host",
  "hardware": "MMDVM",
  "firmware": "20240210_PS4",
  "tx": "438.8000",
  "rx": "431.2000",
  "colorcode": 1,
  "status": 3,
  "lastKnownMaster": 2061,
  "lat": 50.0000,
  "lng": 4.0000,
  "city": "Sample City",
  "website": "https://example.org",
  "pep": 25,
  "agl": 100,
  "priorityDescription": "Sample description",
  "description": "Sample long description",
  "created_at": "2022-07-19T15:59:26.000000Z",
  "updated_at": "2024-11-25T18:07:09.000000Z",
  "last_seen": "2026-03-29 13:08:30",
  "statusText": "Both Slots Linked"
}
```

字段含义：

- `id`
  - 设备 `DMR ID`
- `callsign`
  - 设备呼号
- `linkname`
  - 设备在 BrandMeister 侧的接入名称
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
  - 状态码
- `statusText`
  - 状态的人类可读说明
- `lastKnownMaster`
  - 当前或最近一次接入的 `master`
- `lat`
  - 纬度
- `lng`
  - 经度
- `city`
  - 城市或位置描述
- `website`
  - 公开网站
- `pep`
  - 发射功率线索，当前公开语义未见完整官方字段说明
- `agl`
  - 天线离地高度线索，通常可按 `Above Ground Level` 理解
- `priorityDescription`
  - 简短展示说明
- `description`
  - 备注或详细说明文本
- `created_at`
  - 设备记录创建时间
- `updated_at`
  - 设备记录最近更新时间
- `last_seen`
  - 系统最近一次看到该设备的时间

`status / statusText` 枚举（当前实测）：

- `0` = `Not Linked`
- `1` = `Slot One Linked`
- `2` = `Slot Two Linked`
- `3` = `Both Slots Linked`
- `4` = `DMO`

### 2.5 Device Profile

接口：

- `https://api.brandmeister.network/v2/device/208068/profile`

用途：

- 获取单设备的组配置画像

样例：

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

字段含义：

- `blockedGroups`
  - 被显式屏蔽的 TalkGroup 列表
- `dynamicSubscriptions`
  - 动态订阅组列表
- `clusters`
  - 集群配置或关联对象，具体业务语义需要结合更多样本确认
- `staticSubscriptions`
  - 静态订阅的 TalkGroup 列表
- `timedSubscriptions`
  - 定时订阅组列表
- `staticSubscriptions[].talkgroup`
  - TalkGroup 编号
- `staticSubscriptions[].slot`
  - 逻辑时隙
- `staticSubscriptions[].repeaterid`
  - 设备 `DMR ID`
- `timedSubscriptions[].recordid`
  - 定时规则记录 ID
- `timedSubscriptions[].talkgroup`
  - 目标 TalkGroup
- `timedSubscriptions[].slot`
  - 逻辑时隙
- `timedSubscriptions[].data`
  - 定时策略明细，包括起止日期、周几启用、每日开始/结束秒数

### 2.6 Master 列表

接口：

- `https://api.brandmeister.network/v2/master`

用途：

- 获取 BrandMeister 的 Master 列表

说明：

- 当前文档保留该接口作为主服务器主档入口
- 具体返回字段需在接入实现阶段按实抓样本补充

### 2.7 Master 下挂设备列表

接口：

- `https://api.brandmeister.network/v2/device/byMaster/2322`

用途：

- 获取指定 `master` 下挂的设备列表

当前实测：

- `MASTER_ID=2322`
- 返回类型：`JSON Array`
- 当前数量：`405`
- 当前样本中全部记录 `lastKnownMaster = 2322`
- 当前样本中全部设备都有 `lat/lng`

样例：

```json
{
  "id": 228813,
  "callsign": "HB9AK",
  "linkname": "MMDVM Host",
  "hardware": "MMDVM",
  "firmware": "20240210_PS4",
  "tx": "438.3625",
  "rx": "430.7625",
  "colorcode": 8,
  "status": 3,
  "lastKnownMaster": 2322,
  "lat": 47.4582,
  "lng": 8.5805,
  "city": "Kloten Kaserne",
  "website": "https://swiss-artg.ch",
  "pep": 1,
  "agl": 430,
  "priorityDescription": "Multimode Kloten",
  "description": "Das Relais ist im DMR Brandmeister-Netz ...",
  "created_at": "2022-07-19T15:59:28.000000Z",
  "updated_at": "2026-02-17T17:36:42.000000Z",
  "last_seen": "2026-03-29 17:24:39",
  "statusText": "Both Slots Linked"
}
```

字段含义：

- 基本字段与 `v2/device/208068` 高度一致
- 额外价值在于它天然提供 `master -> device` 的当前态关系视角

`status / statusText` 枚举（当前实测）：

- `0` = `Not Linked`
- `1` = `Slot One Linked`
- `2` = `Slot Two Linked`
- `3` = `Both Slots Linked`
- `4` = `DMO`

### 2.8 Cluster 列表

接口：

- `https://api.brandmeister.network/v2/cluster`

用途：

- 获取 Cluster 列表

说明：

- 当前文档保留该接口作为 Cluster 主档入口
- 具体返回字段需在接入实现阶段按实抓样本补充

### 2.9 Cluster 成员列表

接口：

- `https://api.brandmeister.network/v2/cluster/232010/members`

用途：

- 获取指定 Cluster 的成员列表

说明：

- 当前文档保留该接口作为 `cluster -> member` 关系入口
- `232010` 是当前已知样例 Cluster ID
- 具体返回字段需在接入实现阶段按实抓样本补充

## 3. 当前结论

- 当前最稳定、最适合优先接入的是 `talkgroup`、`device`、`device profile`、`device by master`
- `talkgroup/<TG_ID>/devices` 适合沉淀 `device -> talkgroup` 关系
- `device/byMaster/<MASTER_ID>` 适合沉淀 `device -> master` 关系
- `cluster` 与 `cluster/<ID>/members` 需要再补充更多实抓样本后再决定最终语义建模
