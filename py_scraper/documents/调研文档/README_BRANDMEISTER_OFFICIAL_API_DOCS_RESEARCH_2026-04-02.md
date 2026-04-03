# BrandMeister 官方 API 文档调研

更新时间：

- 2026-04-02
- 调研方式：Playwright 打开官方文档页面 + 读取官方 OpenAPI JSON

调研来源：

- 文档页：`https://api.brandmeister.network/docs/`
- OpenAPI：`https://api.brandmeister.network/api-docs?api-docs.json`
- Server Base URL：`https://api.brandmeister.network/v2/`

## 1. 调研结论摘要

本次调研确认，BrandMeister 官方 Swagger / OpenAPI 文档当前暴露了 `13` 个 tag、`88` 个 path。

权限模型分成两类：

- 公开只读接口：无需认证，可直接访问
- 受保护接口：需要 Bearer Token / OAuth2 才能调用

官方文档中的认证定义：

- `api_key`
  - 类型：HTTP Bearer
  - 说明：`Authorization: Bearer <token>`
- `halligan_auth`
  - 类型：OAuth2 Password Flow
  - `tokenUrl`：`https://api.brandmeister.network/v2//oauth/token`
  - `refreshUrl`：`https://api.brandmeister.network/v2//oauth/token/refresh`

返回数据整体可分为几类：

- 设备类：`Device`、`Device Profile`、`Device list item`
- 网络结构类：`Master`、`Cluster`、`MasterCluster`、`MasterClusterMember`
- 业务关系类：`Talkgroup`、`TerminalAffiliation`
- 用户与权限类：`User`、`accessToken`、`rolesAndPermissions`
- 日志与统计类：`DeviceLog`、`EmailLog`、`AdminStats`
- 导出数据类：`/database/users`、`/database/repeaters`

补充说明：

- 官方文档没有把网页在线列表使用的 `infoService` 实时通道纳入 Swagger 文档
- 因此，`Repeaters / Hotspots / Terminals` 的网页实时来源，仍需结合 `infoService` 单独调研
- 文档里不少接口的响应 schema 标注不完整；下文中的“返回数据”优先使用 OpenAPI 已声明的 schema 名称或基础类型

## 2. 主要 Schema 速览

### 2.1 Device

典型字段：

- `id`
- `lastKownMaster`
- `callsign`
- `linkname`
- `hardware`
- `firmware`
- `tx`
- `rx`
- `colorcode`
- `status`
- `lat`
- `lng`
- `city`
- `website`
- `pep`
- `agl`
- `priorityDescription`
- `description`
- `updated_at`
- `created_at`
- `last_seen`
- `permissions`

### 2.2 Terminal

典型字段：

- `id`
- `lastKownMaster`
- `callsign`
- `type`
- `mode`
- `updated_at`
- `created_at`
- `last_seen`

### 2.3 Master

典型字段：

- `id`
- `address`
- `country`

### 2.4 Cluster

典型字段：

- `masterId`
- `clusterName`
- `talkgroup`
- `repeatersOnly`

### 2.5 Talkgroup

典型字段：

- `talkgroup`
- `slot`

### 2.6 其它常见 Schema

- `MasterCluster`
  - `clusterid`、`clustertg`、`clusterExernalTalkgroup`、`members`
- `MasterClusterMember`
  - `repeaterid`、`slot`
- `DeviceLog`
  - `timestamp`、`master`、`repeater`、`message`
- `autocomplete_response`
  - `value`、`label`
- `getRepeater`
  - `contextID`、`ip`、`id`

## 3. 接口清单

说明：

- “权限”列中，`否` 表示文档未声明认证要求
- “返回数据”列中，`unknown` 表示 OpenAPI 文档没有明确声明标准 schema

### 3.1 Device

| 方法 | 路径 | 权限 | 作用 | 返回数据 |
| --- | --- | --- | --- | --- |
| GET | `/device` | 否 | 列出网络中的全部设备（repeaters + hotspots） | unknown |
| GET | `/device/{id}` | 否 | 获取指定设备详情 | unknown |
| PUT | `/device/{id}` | 是 | 更新设备信息 | object |
| DELETE | `/device/{id}` | 是 | 删除指定设备 | object |
| GET | `/device/byMaster/{id}` | 否 | 获取指定 master 下挂设备列表 | array |
| GET | `/device/autocomplete/{search}` | 否 | 设备搜索与自动补全 | array |
| GET | `/device/{id}/profile` | 否 | 获取设备 profile | unknown |
| GET | `/device/byCall` | 否 | 按 callsign 查询设备 | array |
| GET | `/device/{id}/talkgroup` | 否 | 获取设备静态 TalkGroup 列表 | array |
| POST | `/device/{id}/talkgroup` | 是 | 给设备新增静态 TalkGroup | unknown |
| DELETE | `/device/{id}/talkgroup/{slot}/{group}` | 是 | 删除设备某时隙的静态 TalkGroup | object |
| GET | `/device/{id}/action/getRepeater` | 是 | 获取 master 端已知的 repeater 详细上下文 | unknown |
| GET | `/device/{id}/action/dropCallRoute/{slot}` | 是 | 断开设备某 slot 当前入向呼叫路由 | unknown |
| GET | `/device/{id}/action/dropDynamicGroups/{slot}` | 是 | 清空设备某 slot 的动态订阅组 | unknown |
| GET | `/device/{id}/action/dropAutoStaticGroup` | 是 | 删除自动静态组 | unknown |
| GET | `/device/{id}/action/setOpState/{state}` | 是 | 设置设备运行状态 | unknown |
| GET | `/device/{id}/action/removeContext` | 是 | 重置设备连接上下文 | unknown |
| POST | `/device/{id}/cluster` | 是 | 给设备绑定 cluster | unknown |
| DELETE | `/device/{id}/cluster/{clusterId}/{slot}` | 是 | 从设备移除 cluster | object |
| POST | `/device/{id}/timedtalkgroup` | 是 | 给设备添加定时 TalkGroup | object |
| DELETE | `/device/{id}/timedtalkgroup/{talkgroup}` | 是 | 删除设备定时 TalkGroup | object |
| PUT | `/device/{id}/devicepassword` | 是 | 设置设备密码 | object |

返回数据说明：

- `/device/{id}`、`/device/byMaster/{id}`、`/device/{id}/profile` 是当前最有价值的设备主档接口
- `Device` schema 已声明的核心字段包括：`id`、`callsign`、`linkname`、`hardware`、`firmware`、`tx`、`rx`、`colorcode`、`status`、`lat`、`lng`、`city`、`website`、`last_seen`
- `profile` 相关接口用于承载静态组、动态组、定时组和 cluster 配置

### 3.2 Terminal

| 方法 | 路径 | 权限 | 作用 | 返回数据 |
| --- | --- | --- | --- | --- |
| GET | `/terminal/byCall` | 否 | 按 callsign 查询终端 | array |
| GET | `/terminal/{id}/talkgroup` | 是 | 获取终端 TalkGroup 列表 | array |
| POST | `/terminal/{id}/talkgroup` | 是 | 给终端新增 TalkGroup | object |
| DELETE | `/terminal/{id}/talkgroup/{group}` | 是 | 删除终端 TalkGroup | object |

返回数据说明：

- `Terminal` schema 已声明字段：`id`、`lastKownMaster`、`callsign`、`type`、`mode`、`updated_at`、`created_at`、`last_seen`
- 终端接口在官方文档中的覆盖面明显少于设备接口

### 3.3 Master

| 方法 | 路径 | 权限 | 作用 | 返回数据 |
| --- | --- | --- | --- | --- |
| GET | `/master` | 否 | 获取全部公开 master 服务器 | array |
| GET | `/master/{id}` | 否 | 获取指定 master 详情 | array |
| GET | `/master/{id}/clusters` | 否 | 获取 master 上的 clusters | array |
| GET | `/master/{id}/stats` | 是 | 获取 master 统计信息 | object |
| GET | `/master/{id}/bridges` | 是 | 获取 master bridge 信息 | array[object] |

返回数据说明：

- `Master` schema 已声明字段：`id`、`address`、`country`
- `/master/{id}/clusters` 与 cluster 建模直接相关
- `/master/{id}/stats`、`/master/{id}/bridges` 属于更偏运维视角的接口

### 3.4 Cluster

| 方法 | 路径 | 权限 | 作用 | 返回数据 |
| --- | --- | --- | --- | --- |
| GET | `/cluster` | 否 | 获取全部 clusters | array |
| POST | `/cluster` | 是 | 新增 cluster | unknown |
| GET | `/cluster/{id}` | 否 | 获取单个 cluster | unknown |
| DELETE | `/cluster/{id}` | 是 | 删除 cluster | unknown |
| GET | `/cluster/{id}/members` | 否 | 获取 cluster 成员 | object |
| POST | `/cluster/{id}/talkgroup` | 是 | 给 cluster 添加 external talkgroup | object |
| DELETE | `/cluster/{id}/talkgroup` | 是 | 从 cluster 删除 external talkgroup | object |
| GET | `/cluster/byName` | 否 | 按名称查询 cluster | array |
| GET | `/cluster/byMaster/{id}` | 否 | 查询指定 master 下的 cluster | array |

返回数据说明：

- `Cluster` schema 已声明字段：`masterId`、`clusterName`、`talkgroup`、`repeatersOnly`
- `MasterCluster` schema 已声明字段：`clusterid`、`clustertg`、`clusterExernalTalkgroup`、`members`
- `MasterClusterMember` schema 已声明字段：`repeaterid`、`slot`

### 3.5 Talkgroup

| 方法 | 路径 | 权限 | 作用 | 返回数据 |
| --- | --- | --- | --- | --- |
| GET | `/talkgroup` | 否 | 获取全部 TalkGroup 字典 | object |
| GET | `/talkgroup/{id}` | 否 | 获取单个 TalkGroup | object |
| GET | `/talkgroup/{id}/devices` | 否 | 获取某 TalkGroup 下的设备列表 | array[object] |

返回数据说明：

- `talkgroup` 是当前最稳定的公开只读接口之一
- `Talkgroup` schema 已声明字段：`talkgroup`、`slot`
- `/talkgroup/{id}/devices` 适合提取 `device -> talkgroup` 关系

### 3.6 User

| 方法 | 路径 | 权限 | 作用 | 返回数据 |
| --- | --- | --- | --- | --- |
| POST | `/user/whoAmI` | 是 | 返回当前 token 对应用户及 token 信息 | object |
| POST | `/user/logout` | 是 | 注销当前 token | object |
| PUT | `/user/objectPermission` | 是 | 给用户添加对象级权限 | object |
| DELETE | `/user/objectPermission/{id}` | 是 | 删除对象级权限 | object |
| GET | `/user/byID/{id}` | 否 | 按 DMR ID 查询用户 | object |
| GET | `/user/byCall/{call}` | 否 | 按 callsign 查询用户 ID 列表 | array |
| GET | `/user/get/{call}` | 是 | 获取用户详情 | object |
| PUT | `/user/picture` | 是 | 上传头像 | object |
| PUT | `/user/password` | 是 | 修改密码 | object |
| POST | `/user/profile` | 是 | 修改 profile | object |
| GET | `/user/token` | 是 | 获取个人 token 列表 | array |
| POST | `/user/token` | 是 | 创建个人访问 token | unknown |
| DELETE | `/user/token/{id}` | 是 | 撤销个人访问 token | object |

返回数据说明：

- `User` schema 已声明字段：`id`、`name`、`username`、`password`、`email`
- `/user/whoAmI` 是理解权限边界和 token 生命周期的核心接口

### 3.7 Selfcare

| 方法 | 路径 | 权限 | 作用 | 返回数据 |
| --- | --- | --- | --- | --- |
| GET | `/selfcare/{id}` | 是 | 获取 selfcare profile | object |
| PUT | `/selfcare/{id}` | 是 | 更新 selfcare profile | object |
| GET | `/selfcare/byCall` | 是 | 按 callsign 获取 selfcare profile | array[object] |
| POST | `/selfcare/{id}/secureaccess` | 是 | 开启安全访问会话 | object |
| PUT | `/selfcare/{id}/devicepassword` | 是 | 设置设备密码 | object |
| DELETE | `/selfcare/{id}/devicepassword` | 是 | 删除设备密码 | object |
| PUT | `/selfcare/{id}/otp` | 是 | 设置 OTP key | object |
| GET | `/selfcare/autocomplete/` | 否 | 自助管理页面的自动补全 | array |

返回数据说明：

- `selfcare` 系列接口主要面向设备所有者或用户自助配置
- 与 `/device/{id}/devicepassword` 有明显功能重叠，但权限语义不同

### 3.8 Registry

| 方法 | 路径 | 权限 | 作用 | 返回数据 |
| --- | --- | --- | --- | --- |
| GET | `/registry/{id}` | 否 | 查询 registry profile | object |
| GET | `/registry/byCall/{call}` | 否 | 按 callsign 查询 registry profiles | array[object] |

返回数据说明：

- `RegistryTalkgroup` schema 已声明字段：`ID`、`Name`、`Owner`、`Timeout`、`Active`
- 这类接口更偏注册信息查询，不是实时在线状态接口

### 3.9 Stats

| 方法 | 路径 | 权限 | 作用 | 返回数据 |
| --- | --- | --- | --- | --- |
| POST | `/stats` | 否 | 通用统计接口 | object |
| GET | `/stats/{id}` | 否 | 获取指定 DMR ID 的统计信息 | object |

返回数据说明：

- 文档中仅给出统计接口存在，但没有充分展开返回字段
- 若后续要接入统计数据，建议单独实抓样本补齐字段语义

### 3.10 Database

| 方法 | 路径 | 权限 | 作用 | 返回数据 |
| --- | --- | --- | --- | --- |
| GET | `/database/users` | 否 | 导出用户数据库 | array[object] |
| GET | `/database/repeaters` | 否 | 导出 repeater 数据库 | array[object] |

返回数据说明：

- 这两个接口明显偏批量导出用途
- 适合做全量快照，不适合替代实时在线接口

### 3.11 DeviceLogs

| 方法 | 路径 | 权限 | 作用 | 返回数据 |
| --- | --- | --- | --- | --- |
| GET | `/deviceLogs/byCall/{callsign}` | 是 | 查询某 callsign 的设备日志 | array |

返回数据说明：

- `DeviceLog` schema 已声明字段：`timestamp`、`master`、`repeater`、`message`

### 3.12 Admin

| 方法 | 路径 | 权限 | 作用 | 返回数据 |
| --- | --- | --- | --- | --- |
| GET | `/admin/device/byCall/{callsign}` | 是 | 按 callsign 查询设备 | array |
| GET | `/admin/note` | 是 | 查询全部 admin notes | array |
| PUT | `/admin/note` | 是 | 新建 admin note | array |
| DELETE | `/admin/note/{id}` | 是 | 删除 admin note | array |
| GET | `/admin/note/byCall/{callsign}` | 是 | 按 callsign 查询 admin notes | array |
| GET | `/admin/stats/user` | 是 | 用户统计 | array |
| GET | `/admin/talkgroup` | 是 | 获取全部 talkgroups | unknown |
| PUT | `/admin/talkgroup` | 是 | 新建 talkgroup | unknown |
| GET | `/admin/talkgroup/{id}` | 是 | 获取 talkgroup | unknown |
| POST | `/admin/talkgroup/{id}` | 是 | 更新 talkgroup | unknown |
| DELETE | `/admin/talkgroup/{id}` | 是 | 删除 talkgroup | object |
| GET | `/admin/user` | 是 | 列出全部用户 | unknown |
| PUT | `/admin/user` | 是 | 新建用户 | unknown |
| GET | `/admin/user/activation` | 是 | 获取待激活用户 | unknown |
| GET | `/admin/user/byUsername/{username}` | 是 | 按用户名查用户 | unknown |
| GET | `/admin/user/{id}` | 是 | 获取用户详情 | unknown |
| POST | `/admin/user/{id}` | 是 | 更新用户 | unknown |
| GET | `/admin/user/autocomplete/{search}` | 是 | 用户搜索与自动补全 | array |
| GET | `/admin/permissions` | 是 | 获取角色与权限列表 | array |
| PUT | `/admin/user/{id}/role` | 是 | 给用户添加角色 | unknown |
| DELETE | `/admin/user/{id}/role/{role}` | 是 | 删除用户角色 | unknown |
| POST | `/admin/user/{id}/enable` | 是 | 启用用户 | unknown |
| POST | `/admin/user/{id}/disable` | 是 | 禁用用户并撤销 token | unknown |
| POST | `/admin/user/{id}/activate` | 是 | 激活用户 | unknown |
| POST | `/admin/user/{id}/deactivate` | 是 | 停用用户 | unknown |
| GET | `/admin/user/{id}/activity` | 是 | 获取用户活动 | unknown |
| GET | `/admin/user/{id}/checkemail` | 是 | 查询外部邮件检查结果 | object |
| GET | `/admin/user/{id}/check` | 是 | 查询用户检查结果 | object |
| GET | `/admin/user/{id}/resendactivation` | 是 | 重发激活邮件 | object |
| GET | `/admin/user/{id}/passwordreset` | 是 | 发送密码重置 | object |
| GET | `/admin/user/{id}/token` | 是 | 获取用户 token 列表 | array |
| POST | `/admin/user/{id}/token` | 是 | 为用户创建个人 token | unknown |
| DELETE | `/admin/user/{id}/token/{token}` | 是 | 删除用户 token | unknown |
| GET | `/admin/emaillogs/byCall/{callsign}` | 是 | 按 callsign 查询邮件日志 | array |

返回数据说明：

- `Admin` 接口全部需要权限
- 这部分更偏运维、审核、后台治理，不适合作为公开抓取入口

## 4. 对接 BrandMeister 时最值得优先使用的官方接口

如果目标是把 BrandMeister 作为结构化数据源接入，优先级建议如下：

1. `/talkgroup`
   - 作用：获取 TalkGroup 全量字典
   - 权限：无需认证
   - 返回：`object`
2. `/talkgroup/{id}/devices`
   - 作用：建立 `talkgroup -> device` 关系
   - 权限：无需认证
   - 返回：`array[object]`
3. `/device/{id}`
   - 作用：获取设备主档
   - 权限：无需认证
   - 返回：设备详情对象
4. `/device/{id}/profile`
   - 作用：获取静态组、动态组、定时组、cluster 等配置画像
   - 权限：无需认证
   - 返回：profile 对象
5. `/device/byMaster/{id}`
   - 作用：建立 `master -> device` 关系
   - 权限：无需认证
   - 返回：设备数组
6. `/master`
   - 作用：获取 master 主档列表
   - 权限：无需认证
   - 返回：master 数组
7. `/cluster` 与 `/cluster/{id}/members`
   - 作用：补充 cluster 结构和成员关系
   - 权限：无需认证
   - 返回：cluster / member 结构

## 5. 当前调研结论

- 官方文档已经覆盖了 BrandMeister 大部分“主档 + 关系 + 管理”接口
- 公开只读接口足以支撑 `talkgroup`、`device`、`master`、`cluster` 的基础建模
- 设备管理动作、终端写操作、selfcare、admin 等接口基本都需要 Bearer Token
- 官方文档没有纳入网页在线列表依赖的 `infoService` 实时通道，所以“网页实时在线设备”不能只靠 Swagger 文档完成
- 若后续要把 BrandMeister 接入 `py_scraper`，最佳组合仍然是：
  - 官方 OpenAPI 接口负责结构化主档和关系
  - `infoService` 负责网页实时在线设备列表
