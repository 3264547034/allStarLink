# AllStarLink 数据源调研报告

更新时间：
- 2026-03-31

调研方式：
- 使用 Playwright 实测公开页面与公开接口
- 对照项目内已有 `AllStarLink` 模块源码中的解析逻辑与字段映射

已确认采用的公开线索：
- [AllStarLink 官网](https://allstarlink.org/)
- [AllStarLink Active Nodes List](https://stats.allstarlink.org/)
- [AllStarLink 用户与节点计数](https://allstarlink.org/users-nodes.txt)
- [AllStarLink 节点列表接口](https://stats.allstarlink.org/api/stats/nodeList)
- [AllStarLink 节点详情接口示例 2000](https://stats.allstarlink.org/api/stats/2000)
- [AllStarLink 节点详情页示例 2000](https://stats.allstarlink.org/stats/2000)
- [AllStarLink 地图数据接口](https://stats.allstarlink.org/api/stats/mapData)

## 1. 调研结论摘要

本次调研确认，`AllStarLink` 是一个通过 `VoIP` 连接业余无线电中继台、远程基站和热点节点的公开网络。

公开可获取的数据主要包括：

1. 节点列表数据
2. 单节点详情数据
3. 节点之间的连接关系数据
4. 节点地理位置数据
5. 全网注册用户数与节点数统计

公开数据能够支持构建以下对象与关系：

- `Node` 主档
- `Node -> Node` 连接关系
- `Node` 地理分布
- `Node` 所属站点与服务器信息
- 节点在线状态与连接数量

## 1.1 AllStarLink 是什么

根据 [AllStarLink 官网](https://allstarlink.org/) 首页公开描述：

- `AllStarLink` 是一个业余无线电中继台、远程基站和热点节点通过 `VoIP` 互联的网络
- 系统运行在专用计算机上，底层基于 `Asterisk PBX`
- 节点通过 `app_rpt` 与无线电设备连接，并通过 `VoIP` 与其他系统互联
- 公开描述中同时提到支持来自 `Echolink`、其他 `VoIP` 客户端以及电话呼入的连接

### 1.1.1 基础知识

从官网公开描述和公开统计页面可以整理出 `AllStarLink` 的基础结构：

1. 无线电设备
2. 运行 `Asterisk + app_rpt` 的计算机
3. 节点编号
4. 节点之间的 `VoIP` 连接

对应含义如下：

- 无线电设备
  - 可以是中继台、远程基站、热点节点或链路电台
- 运行 `Asterisk + app_rpt` 的计算机
  - 负责把无线电侧音频与控制逻辑接入 `AllStarLink`
- 节点编号
  - 每个节点在网络中使用一个 `Node_ID` 作为公开识别编号
- `VoIP` 连接
  - 节点之间通过互联网建立音频与控制连接

### 1.1.2 节点编号

在 `AllStarLink` 公开页面和公开接口中，节点通常通过 `Node_ID` 标识。

公开数据中与节点编号相关的表现包括：

- [Active Nodes List](https://stats.allstarlink.org/) 中的节点编号列
- [api/stats/<NODE_ID>](https://stats.allstarlink.org/api/stats/2000) 中的 `node`、`Node_ID`
- 节点详情页地址 `https://stats.allstarlink.org/stats/<NODE_ID>`

因此在当前公开数据面中：

- `Node_ID` 是节点主键
- 节点之间的连接关系以 `Node_ID` 表达

### 1.1.3 节点的网络角色

公开资料与统计页面中可见的节点角色可分为两层：

1. 官方首页明确描述的基础角色
2. 统计页面中实际出现的运行形态

基础角色包括：

- `repeater`
- `remote base station`
- `hot spot`

运行形态包括：

- `hub`
- `public hub`
- `repeater`
- `simplex`
- `link`
- `remote base`

## 1.2 节点类型

### 1.2.1 官方公开描述中的节点类型

官网首页明确出现的节点类型包括：

1. `repeater`
2. `remote base station`
3. `hot spot`

含义如下：

- `repeater`
  - 中继节点
  - 负责一定区域内的无线覆盖
- `remote base station`
  - 远程基站节点
  - 允许通过网络远程接入无线电设备
- `hot spot`
  - 热点节点
  - 用于较小范围的个人或局部无线接入

### 1.2.2 公开统计页面中可观察到的节点形态

在 [Active Nodes List](https://stats.allstarlink.org/) 与节点详情页中，可以观察到以下常见形态：

- `hub`
- `public hub`
- `repeater`
- `simplex`
- `link`
- `remote base`

这些形态主要来自节点名称、频率文本、站点描述和详情字段表现。当前公开页面没有单独提供一份正式的类型枚举接口。

### 1.2.3 常见节点类别说明

结合官网公开描述和统计页面中的常见表现，节点类别可整理为以下几类：

#### repeater

- 中继节点
- 面向一定区域的无线覆盖
- 常见公开字段表现包括频率、音调、位置、呼号和连接数

#### remote base

- 远程基站节点
- 对应可远程操作的无线电基站
- 详情接口中存在 `node_remotebase` 标记

#### hot spot

- 热点节点
- 面向较小覆盖范围的接入场景
- 在官网公开描述中与 `repeater`、`remote base station` 并列出现

#### hub

- 枢纽节点
- 常见于多节点汇聚或转接场景
- 在统计页中可见 `hub`、`public hub` 文本

#### link

- 链路节点
- 主要作用是为两个或多个节点之间提供桥接或中转

#### simplex

- 单工节点
- 统计页文本中可见 `simplex`
- 公开页面上通常以频率、位置和呼号方式出现

## 1.3 节点由什么构成

根据官网公开描述与节点详情接口字段，`AllStarLink` 节点由以下几个层面构成：

1. 节点标识层
2. 无线电参数层
3. 网络注册层
4. 部署站点层
5. 连接关系层

对应公开字段表现如下：

- 节点标识层
  - `Node_ID`
  - `callsign`
  - `name`
  - `User_ID`
- 无线电参数层
  - `node_frequency`
  - `node_tone`
  - `node_remotebase`
  - `node_freqagile`
- 网络注册层
  - `Status`
  - `ipaddr`
  - `port`
  - `regseconds`
  - `iptime`
- 部署站点层
  - `server.Server_Name`
  - `server.Affiliation`
  - `server.SiteName`
  - `server.Location`
  - `server.Latitude`
  - `server.Logitude`
  - `server.TimeZone`
- 连接关系层
  - `stats.data.links`
  - `stats.data.nodes`
  - `stats.data.linkedNodes`

## 1.4 节点之间如何联通

`AllStarLink` 节点之间通过 `VoIP` 联通。

在公开详情接口中，节点连接关系主要通过以下字段表达：

- `stats.data.links`
  - 当前节点已连接的目标节点编号列表
- `stats.data.nodes`
  - 连接模式字符串
  - 样式为 `T617441,C1003,T53965`
- `stats.data.linkedNodes`
  - 已连接目标节点的详情对象列表

### 1.4.1 已观察到的连接类型前缀

项目内 [constants.py](D:\Tools\developer\code\allstarLink_trae\py_scraper\src\link_scraper\modules\allstarlink\source\constants.py) 当前定义了以下前缀：

- `T` = `Transceive`
- `R` = `RX Only`
- `L` = `Local`
- `P` = `Permanent`

Playwright 实测样本中还观察到：

- `C1003`

当前公开页面和当前项目源码中都没有对应的正式字段说明，现有项目代码会将未识别前缀归为 `Unknown`。

### 1.4.2 节点连接关系示意

公开接口中的关系可表达为：

```text
ASLNode(2329) --CONNECTED_TO[T]--> ASLNode(1002)
ASLNode(2329) --CONNECTED_TO[C]--> ASLNode(1003)
ASLNode(2329) --CONNECTED_TO[T]--> ASLNode(53965)
ASLNode(2329) --CONNECTED_TO[T]--> ASLNode(1001)
```

其中：

- 关系方向由当前查询节点指向其 `linkedNodes`
- 关系类型前缀来自 `stats.data.nodes`

## 2. 已确认的公开页面与接口

## 2.1 官网首页

- 地址：[AllStarLink 官网](https://allstarlink.org/)
- 页面公开描述了网络定位、节点类型和系统基础架构

Playwright 实测可见关键信息：

- 首页将 `AllStarLink` 定义为通过 `VoIP` 互联的业余无线电网络
- 首页说明系统运行在专用计算机上，底层基于 `Asterisk PBX` 与 `app_rpt`

## 2.2 用户与节点计数

- 地址：[users-nodes.txt](https://allstarlink.org/users-nodes.txt)
- 返回格式为纯文本

Playwright 实测样本：

```text
44096
46836
```

当前页面行为显示该文本用于公开展示用户数和节点数统计。

## 2.3 Active Nodes List 页面

- 地址：[Active Nodes List](https://stats.allstarlink.org/)
- 页面展示当前活动节点列表

Playwright 实测确认：

- 页面标题：`AllStarLink Active Nodes List`
- 页面通过前端请求节点列表接口加载数据
- 页面中存在节点详情页与节点网络图入口

## 2.4 节点列表接口

- 地址：[api/stats/nodeList](https://stats.allstarlink.org/api/stats/nodeList)
- 当前页面使用方式：`POST`

Playwright 在页面上下文中执行：

```javascript
fetch('https://stats.allstarlink.org/api/stats/nodeList', { method: 'POST' })
```

返回结果为 `JSON`，顶层结构如下：

```json
{
  "draw": 1,
  "recordsTotal": 11662,
  "recordsFiltered": 11640,
  "data": [
    [
      "<a href=\"/stats/491360\" target=\"blank\">491360</a> nnx",
      "<a href=\"/stats/491360/networkMap\" target=\"blank\"><i class='fa fa-lg fa-fw fa-bullseye'></i></a>",
      "KA1CNF",
      "447.000",
      "114.8",
      "West Walworth, NY",
      "United States",
      "Hamshack",
      "Drumlins",
      1
    ]
  ],
  "totalRegistered": 46836
}
```

字段含义：

- `draw`
  - DataTables 请求序号
- `recordsTotal`
  - 接口可见总记录数
- `recordsFiltered`
  - 当前过滤条件下的记录数
- `data`
  - 节点列表行数组
- `totalRegistered`
  - 全网注册节点总数

`data` 每行字段含义根据页面列头与实际样本对应如下：

1. `node_html`
   - 节点编号列
   - 含节点详情页链接
   - 可能附带 `nnx` 标记
2. `bubble_html`
   - 网络图入口列
   - 链接到 `/stats/<NODE_ID>/networkMap`
3. `callsign`
   - 节点呼号
4. `frequency`
   - 频率
5. `tone`
   - 音频音调或 CTCSS/DCS 文本
6. `location`
   - 位置文本
7. `country`
   - 国家
8. `site_name`
   - 站点名称
9. `affiliation`
   - 关联组织或归属
10. `connection_count`
   - 当前连接数量

## 2.5 节点详情页

- 地址示例：[Node 2000](https://stats.allstarlink.org/stats/2000)
- 页面展示单节点状态、站点信息、连接信息和统计信息

Playwright 实测可见信息包括：

- `Node 2000`
- `WB6NIL`
- 统计信息区块
- 当前连接列表或 `No connections`

## 2.6 节点详情接口

- 地址模式：`https://stats.allstarlink.org/api/stats/<NODE_ID>`
- 返回格式：`JSON`
- 返回结构存在“在线节点 / 离线节点”差异，不能假设 `stats`、`stats.user_node`、`stats.data` 一定完整存在

### 2.6.0 在线 / 离线节点返回差异

- 在线节点
  - 通常会返回较完整的 `stats`
  - 常见可用字段包括：
    - `stats.user_node`
    - `stats.data`
    - `stats.data.linkedNodes`
  - 当前节点的在线状态通常可以从 `stats.user_node.Status` 读取
- 离线节点
  - 可能没有可用的在线状态字段
  - 也可能出现 `stats` 为 `null`、`stats.user_node` 缺失、`stats.data` 缺失等情况
  - 即使 `stats` 不完整，顶层 `node` 仍可能存在，并且可用于读取节点静态信息
- 结论
  - 解析策略不能只依赖 `stats.user_node`
  - 应优先尝试读取 `stats.user_node`；若不存在或不可用，再回退读取顶层 `node`
  - 在线判断不能只根据“有没有详情接口返回”，而应基于 `Status` 是否存在以及其取值

### 2.6.1 详情接口样本 2000

```json
{
  "stats": {
    "node": 2000,
    "data": {
      "links": ["617441"],
      "nodes": "T617441",
      "linkedNodes": [
        {
          "Node_ID": 617441,
          "callsign": "WR0Y",
          "node_frequency": "446.200",
          "node_tone": "141.3"
        }
      ]
    },
    "user_node": {
      "Node_ID": 2000,
      "User_ID": 141443,
      "Status": "UP",
      "callsign": "WB6NIL",
      "name": "ASL Public Hub",
      "ipaddr": "44.224.237.25",
      "port": "4569",
      "node_frequency": "",
      "node_tone": "",
      "node_remotebase": 0,
      "node_freqagile": 0,
      "is_nnx": 0,
      "server": {
        "Server_ID": 103,
        "Server_Name": "sfo0",
        "Affiliation": "AllStarLink",
        "SiteName": "Los Angeles",
        "Latitude": "34.051730",
        "Logitude": "-118.244648",
        "Location": "Los Angeles, CA",
        "TimeZone": "America/Los_Angeles"
      }
    }
  },
  "node": 2000,
  "keyups": [],
  "time": 1774900000
}
```

### 2.6.2 详情接口顶层字段含义

- `stats`
  - 节点详情主体
  - 在线节点通常较完整
  - 离线节点场景下可能为 `null`，或其内部字段不完整
- `node`
  - 当前节点的静态主档对象
  - 当 `stats.user_node` 不可用时，可作为静态字段回退来源
- `keyups`
  - 当前响应中的 keyup 事件列表
- `time`
  - 当前响应耗时或接口统计时间

### 2.6.3 `stats` 字段含义

- `stats.node`
  - 当前节点编号
- `stats.id`
  - 详情记录主键或统计记录标识
- `stats.data`
  - 当前节点的动态统计与连接关系数据
- `stats.user_node`
  - 当前节点的主档信息
  - 若节点在线，通常这里最完整
  - 若节点离线，这个对象可能不存在，或其中缺少 `Status`
- `stats.created_at`
  - 该统计记录创建时间
- `stats.updated_at`
  - 该统计记录最近更新时间

### 2.6.4 `stats.data` 字段含义

- `apprptuptime`
  - 当前上报运行时长
- `totalexecdcommands`
  - 累积执行命令次数
- `totalkeyups`
  - 累积 keyup 次数
- `totaltxtime`
  - 累积发射时长
- `apprptvers`
  - 软件版本
- `timeouts`
  - 超时次数
- `links`
  - 已连接节点编号数组
- `keyed`
  - 当前是否处于 keyed 状态
- `time`
  - 当前统计时间戳
- `seqno`
  - 序列号
- `keytime`
  - keyed 相关时长或时间计数
- `totalkerchunks`
  - talker 分片统计值
- `nodes`
  - 连接模式字符串
  - 每段通常由“连接类型前缀 + 节点编号”组成
- `linkedNodes`
  - 已连接节点详情对象数组

### 2.6.5 `stats.user_node` 字段含义

- `Node_ID`
  - 节点编号
- `User_ID`
  - 所属用户编号
- `Status`
  - 当前状态
  - 在线节点通常存在
  - 离线节点不应假设该字段一定存在
- `name`
  - 节点号
- `callsign`
  - 呼号
- `ipaddr`
  - 当前注册 IP
- `port`
  - 当前端口
- `regseconds`
  - 注册持续秒数
- `iptime`
  - 最近 IP 记录时间
- `node_frequency`
  - 节点频率
- `node_tone`
  - 节点音调
- `node_remotebase`
  - 是否远程基站标记
- `node_freqagile`
  - 是否频率敏捷标记
- `is_nnx`
  - 是否带有 `nnx` 标记
- `server`
  - 节点所在服务器与站点信息

### 2.6.5.1 顶层 `node` 的含义

- 顶层 `node` 与 `stats.user_node` 字段结构高度接近
- 在离线节点场景下，顶层 `node` 更适合作为静态字段兜底来源
- 可从顶层 `node` 读取的常见静态字段包括：
  - `Node_ID`
  - `User_ID`
  - `Status`
  - `name`
  - `ipaddr`
  - `port`
  - `node_frequency`
  - `node_tone`
  - `callsign`
  - `access_reverseautopatch`
  - `access_telephoneportal`
  - `access_webtransceiver`
  - `access_functionlist`
  - `is_nnx`
  - `server`
- 实际采集建议
  - 主节点基础信息优先取 `stats.user_node`
  - 若 `stats.user_node` 不存在、为 `null` 或不完整，则回退到顶层 `node`

### 2.6.6 `stats.user_node.server` 字段含义

- `Server_ID`
  - 服务器编号
- `Server_Name`
  - 服务器名称
- `Affiliation`
  - 关联组织
- `SiteName`
  - 站点名称
- `Latitude`
  - 纬度
- `Logitude`
  - 经度
- `Location`
  - 位置文本
- `TimeZone`
  - 时区
- `udpport`
  - UDP 端口
- `proxy_ip`
  - 代理 IP

## 2.7 地图数据接口

- 地址：[api/stats/mapData](https://stats.allstarlink.org/api/stats/mapData)
- 返回格式：制表符分隔文本

Playwright 实测样本：

```text
2000	WB6NIL	34.051730	-118.244648	Los Angeles, CA	ASL Public Hub	
2010	WA6ZFT	32.757322	-116.977882	La Mesa, CA	446.880-	88.5
```

按行字段可解析为：

1. `node_id`
2. `callsign`
3. `latitude`
4. `longitude`
5. `location`
6. `label_1`
7. `label_2`

其中 `label_1`、`label_2` 在不同节点上可能承载不同文本，实际样本中可见节点名称、频率、音调等内容。

## 2.8 节点网络图

- 地址模式：`https://stats.allstarlink.org/stats/<NODE_ID>/networkMap`

Playwright 实测确认该地址可直接访问，页面表现为网络图图片资源入口。当前未观察到对应的独立公开 `JSON` 拓扑接口。

## 3. 节点关系建模含义

基于当前公开接口，`AllStarLink` 节点关系可直接表达为 `node -> node`。

关系来源：

- `stats.data.links`
- `stats.data.nodes`
- `stats.data.linkedNodes`

当前公开数据中可以直接获得：

- 当前节点编号
- 对端节点编号
- 对端节点部分详情
- 连接类型前缀

因此公开数据中的关系语义为：

```text
Node A --CONNECTED_TO[mode]--> Node B
```

## 4. 与项目内现有实现的对应关系

项目内 `AllStarLink` 模块当前已存在以下公开接口常量与解析逻辑：

- [settings.py](D:\Tools\developer\code\allstarLink_trae\py_scraper\src\link_scraper\config\settings.py)
- [client.py](D:\Tools\developer\code\allstarLink_trae\py_scraper\src\link_scraper\modules\allstarlink\source\client.py)
- [constants.py](D:\Tools\developer\code\allstarLink_trae\py_scraper\src\link_scraper\modules\allstarlink\source\constants.py)
- [parser.py](D:\Tools\developer\code\allstarLink_trae\py_scraper\src\link_scraper\modules\allstarlink\source\parser.py)
- [mapper.py](D:\Tools\developer\code\allstarLink_trae\py_scraper\src\link_scraper\modules\allstarlink\source\mapper.py)

对应关系如下：

- `nodeList`
  - 当前线上实测方式为 `POST https://stats.allstarlink.org/api/stats/nodeList`
- `node detail`
  - 当前线上实测方式为 `GET https://stats.allstarlink.org/api/stats/<NODE_ID>`
- `mapData`
  - 当前线上实测方式为 `GET https://stats.allstarlink.org/api/stats/mapData`
- 连接前缀解析
  - 当前项目内已实现 `T / R / L / P`

## 5. 公开数据源清单

| 类型 | 地址 | 返回形式 | 已验证内容 |
| --- | --- | --- | --- |
| 官网首页 | [allstarlink.org](https://allstarlink.org/) | HTML | 系统定位、节点类型、基础架构 |
| 用户与节点计数 | [users-nodes.txt](https://allstarlink.org/users-nodes.txt) | 纯文本 | 全网统计数字 |
| 活动节点页 | [stats.allstarlink.org](https://stats.allstarlink.org/) | HTML | 活跃节点列表 |
| 节点列表接口 | [api/stats/nodeList](https://stats.allstarlink.org/api/stats/nodeList) | JSON | 节点列表、连接数、注册总数 |
| 单节点详情接口 | [api/stats/{id}](https://stats.allstarlink.org/api/stats/2000) | JSON | 主档、站点、连接关系 |
| 地图数据接口 | [api/stats/mapData](https://stats.allstarlink.org/api/stats/mapData) | TSV 文本 | 节点地理坐标 |
| 节点详情页 | [stats/{id}](https://stats.allstarlink.org/stats/2000) | HTML | 单节点状态详情 |
| 节点网络图 | [stats/{id}/networkMap](https://stats.allstarlink.org/stats/2000/networkMap) | 图片 | 节点网络图 |

## 6. 小结

`AllStarLink` 当前存在公开可访问的节点列表接口、节点详情接口和地图数据接口。

公开接口可以直接提供：

- 节点主档信息
- 节点地理位置
- 节点站点与服务器信息
- 节点之间的连接关系
- 节点连接模式前缀

其中 `node -> node` 拓扑关系是当前已验证公开数据中最明确的一类关系。
