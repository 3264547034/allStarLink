# AREDN 数据源调研报告

更新时间：

- 2026-03-18

调研方式：

- 使用浏览器直接访问 AREDN 官方世界地图、官方文档与官方论坛公开页面
- 重点验证公开可抓取的数据范围、世界地图聚合数据、节点本地 API 能力，以及是否适合作为新的用户画像分析数据源

已确认页面：

- [AREDN World Map](https://worldmap.arednmesh.org/)
- [AREDN World Map JSON](https://worldmap.arednmesh.org/data/out.json)
- [Tools for Integrators](https://docs.arednmesh.org/en/latest/arednHow-toGuides/devtools.html)
- [AREDN node API?](https://www.arednmesh.org/content/aredn-node-api)

## 1. 什么是 AREDN，AREDN 的节点定位是什么

## 1.1 什么是 AREDN

AREDN 是：

- `Amateur Radio Emergency Data Network`

它本质上是一个基于业余无线电频段和专用固件构建的网状数据网络系统。

与传统语音中继系统不同，AREDN 的核心目标不是“房间/语音频道”，而是：

- 构建可承载 IP 网络业务的无线 Mesh 基础设施
- 让节点之间通过 RF、DTD、WireGuard、Supernode 等方式互联
- 在网络上承载应用和服务，例如网页服务、测速、视频、PBX、MeshChat、监控、应急业务系统等

因此，AREDN 更接近：

- 无线 Mesh 基础设施网络
- 节点与链路网络
- 设备与服务承载网络

而不是：

- 以“房间/频道/会议室”为中心的社交或语音拓扑系统

## 1.2 AREDN 的节点定位

AREDN 中的节点，本质上是 Mesh 网络中的网络设备实例。它们通常具备以下角色之一或多个：

1. **射频接入节点**
   - 通过 2.4 GHz、3.4 GHz、5 GHz、900 MHz、HaLow 等频段进行 RF 互联

2. **链路中继节点**
   - 与其他节点建立 RF / DTD / WireGuard 链路，承担网络转发能力

3. **服务承载节点**
   - 对外提供本地或全网可见的应用服务

4. **隧道节点**
   - 通过 WireGuard 或 legacy tunnel 把不同区域网络接入更大范围的 Mesh

5. **Supernode**
   - 作为超级互联节点，承担更大范围的跨网络互联

6. **Gateway 节点**
   - 具有一定网关属性，可承担 WAN 共享或外部网络接入能力

所以，AREDN 的“节点”不是抽象用户账号，也不是语音房间成员，而更像：

- 一个可定位的无线网络设备
- 一个有硬件属性、射频属性、链路属性、服务属性和地理属性的网络实体

这意味着 AREDN 非常适合构建：

- 节点画像
- 设备画像
- 区域覆盖画像
- 链路拓扑画像
- 服务生态画像
- 节点角色画像

## 1.3 当前公开数据对 AREDN 的建模结论

基于本次调研，AREDN 更适合被建模为：

1. 节点目录数据源
2. 节点地理分布数据源
3. 节点间拓扑边关系数据源
4. 设备与固件画像数据源
5. 服务发现与服务发布数据源

不适合被建模为：

1. 房间数据源
2. 会议室数据源
3. 节点加入房间/频道的数据源

原因是当前没有发现 AREDN 存在类似 AllStarLink / WIRES-X 那种“房间”结构。

## 2. 能获取到的 API，API 的请求结果内容解析

## 2.1 公开聚合 API：AREDN 世界地图 JSON

当前最有价值的公开数据源是：

- `https://worldmap.arednmesh.org/data/out.json`

该接口特点：

- 公开可访问
- 无需登录
- 返回完整 JSON
- 是当前世界地图的数据基础
- 可以直接用于构建节点表、链路表、地图数据和拓扑图

本次调研时，该接口对应地图汇总数据显示：

- 总节点数：`2564`
- RF 开启节点数：`1399`
- Supernode 数：`83`

### 2.1.1 返回结构概览

返回顶层结构示意：

```json
{
  "version": "1",
  "date": 1773825010390,
  "nodeInfo": [
    {
      "data": {
        "...": "..."
      }
    }
  ]
}
```

字段说明：

- `version`
  - 聚合数据结构版本号

- `date`
  - 世界地图数据生成时间，毫秒级时间戳

- `nodeInfo`
  - 节点列表
  - 每一项包含一个 `data` 对象，表示一个节点的完整聚合信息

### 2.1.2 单节点 `data` 结构说明

下面是根据官方公开返回结果整理的示意，并为字段打注释。

```json
{
  "api_version": "2.0",
  "node": "AA3E-ROCKET-EOC-NORTH",
  "node_details": {
    "model": "Ubiquiti Rocket M (XM)",
    "description": "Sector 120 pointing 340, Montgomery County Pennsylvania.",
    "board_id": "0xe1b2",
    "firmware_mfg": "AREDN",
    "firmware_version": "20260303-6030f5e9",
    "mesh_gateway": false,
    "mesh_supernode": false,
    "hardware": "Ubiquiti Rocket M2"
  },
  "tunnels": {
    "active_tunnel_count": 3
  },
  "lat": 40.156332,
  "lon": -75.411202,
  "gridsquare": "FN20gd",
  "meshrf": {
    "status": "on",
    "mode": "adhoc",
    "ssid": "AREDN-10-v3",
    "channel": 4,
    "chanbw": 10,
    "freq": 2427,
    "azimuth": 360,
    "elevation": 0,
    "height": 30,
    "antenna": {
      "model": "AM-2G15-120",
      "description": "airMAX 2.4 GHz, 15 dBi, 120° Sector",
      "gain": 15,
      "beamwidth": 120
    }
  },
  "sysinfo": {
    "uptime": "9 days, 12:07",
    "loads": [0.27, 0.27, 0.27],
    "freememory": "14236"
  },
  "interfaces": [
    {
      "name": "eth0",
      "mac": "68:72:51:67:2d:1c"
    },
    {
      "name": "wlan0",
      "mac": "68:72:51:66:2d:1c",
      "ip": "10.102.45.28"
    }
  ],
  "link_info": {
    "10.111.96.67": {
      "hostname": "aa3e-rocket-eoc-sw",
      "linkType": "DTD",
      "interface": "br-dtdlink"
    },
    "10.104.242.114": {
      "hostname": "w3afv-nanom2-1-upmer",
      "linkType": "RF",
      "interface": "wlan0",
      "signal": -75,
      "noise": -92
    }
  },
  "lastseen": 1773824402,
  "firstseen": 1773824402,
  "mlat": 40.15651166409907,
  "mlon": -75.41120199999999
}
```

#### 顶层节点字段说明

- `api_version`
  - 节点 sysinfo API 的版本号
  - 可用于判断该节点支持的字段范围

- `node`
  - 节点名称
  - 是当前最主要的节点标识之一

- `lat`
  - 节点真实纬度

- `lon`
  - 节点真实经度

- `mlat`
  - 地图展示用纬度
  - 当多个节点坐标重叠时，地图可能使用偏移后的虚拟坐标

- `mlon`
  - 地图展示用经度

- `gridsquare` / `grid_square`
  - 业余无线电常用网格定位编码

- `firstseen`
  - 聚合系统第一次看到该节点的时间，秒级时间戳

- `lastseen`
  - 聚合系统最近一次看到该节点的时间，秒级时间戳

#### `node_details` 字段说明

- `model`
  - 设备型号或设备主识别型号

- `description`
  - 节点描述文本
  - 常包含站点用途、部署地点、组织归属、安装信息等

- `board_id`
  - 板卡或硬件识别 ID

- `firmware_mfg`
  - 固件来源厂商
  - 常见值包括 `AREDN`、`Other`

- `firmware_version`
  - 固件版本

- `mesh_gateway`
  - 是否具有网关属性

- `mesh_supernode`
  - 是否为 supernode

- `hardware`
  - 硬件设备名称

#### `tunnels` 字段说明

- `active_tunnel_count`
  - 当前活跃隧道数量

部分旧版本节点中，还可能出现：

- `wireguard_tunnel_count`
  - 当前 WireGuard 隧道数量

- `legacy_tunnel_count`
  - 当前 legacy tunnel 数量

#### `meshrf` 字段说明

- `status`
  - RF 状态
  - `on` 表示射频启用，`off` 表示未启用

- `mode`
  - RF 工作模式
  - 常见值如 `adhoc`

- `ssid`
  - 当前 Mesh 无线 SSID

- `channel`
  - 当前信道

- `chanbw`
  - 信道带宽，单位 MHz

- `freq`
  - 中心频率

- `azimuth`
  - 天线主方向角

- `elevation`
  - 仰角

- `height`
  - 天线安装高度

- `antenna.model`
  - 天线型号

- `antenna.description`
  - 天线说明

- `antenna.gain`
  - 天线增益

- `antenna.beamwidth`
  - 波束宽度

#### `sysinfo` 字段说明

- `uptime`
  - 当前在线运行时长

- `loads`
  - 系统负载数组
  - 一般对应 1 分钟、5 分钟、15 分钟负载

- `freememory`
  - 剩余可用内存

#### `interfaces` 字段说明

每个接口对象中常见字段：

- `name`
  - 接口名称

- `mac`
  - 接口 MAC 地址

- `ip`
  - 接口 IP 地址

接口列表可以用于分析：

- 节点是否具备 RF 接口
- 是否具备 DTD 接口
- 是否具备 LAN/WAN 接口
- 是否有 WireGuard 接口

#### `link_info` 字段说明

`link_info` 是按“邻接节点 IP”做 key 的对象。每一项都代表从当前节点可见的一条链路。

常见字段：

- `hostname`
  - 对端节点名称

- `linkType`
  - 链路类型
  - 当前公开数据中常见值包括：
    - `RF`
    - `DTD`
    - `WIREGUARD`
    - `SUPER`
    - 少量 `TUN`
    - 少量 `XLINK`

- `interface`
  - 当前链路使用的本地接口

- `signal`
  - RF 信号强度
  - 仅部分 RF 链路有该字段

- `noise`
  - RF 噪声值
  - 仅部分 RF 链路有该字段

在单节点 API 的增强模式里，还可能拿到：

- `linkQuality`
  - 本端到邻居的链路质量

- `neighborLinkQuality`
  - 邻居回看本端的链路质量

- `olsrInterface`
  - OLSR 接口名

- `tx_rate`
  - 发送速率

- `rx_rate`
  - 接收速率

  1. 基础识别与硬件 (Node & Hardware)
api_version: 接口版本，用于数据解析对齐。
node: 节点全称。AA3E 是呼号，ROCKET-EOC-NORTH 是自定义后缀。
node_details:
model / hardware: 原始设备型号（这里是 Ubiquiti Rocket M2）。
description: 备注信息（本例说明它是指向 340 度、120 度的扇形天线）。
firmware_version: 固件版本。20260303 说明运行的是较新的开发版。
mesh_gateway: 是否作为网格网关（将 Mesh 内部流量转发到普通互联网）。
mesh_supernode: 是否为超级节点（通常指骨干网中转点）。
2. 隧道与网络连接 (Connectivity)
tunnels:
active_tunnel_count: 3。表示有 3 个节点通过 互联网（WireGuard） 跨地域连接到它。
interfaces: 物理网卡信息。
eth0: 有线网口。
wlan0: 无线网卡，IP 10.102.45.28 是该节点在 AREDN 网络内部的唯一地址。
3. 地理位置 (Location)
lat / lon: 用户手动输入的经纬度。
mlat / mlon: “Measured” 经纬度，通常是由连接的 GPS 设备或地图校准生成的更精确位置。
gridsquare: FN20gd。业余无线电专用的梅登海德网格定位码。
4. 射频参数 (Mesh RF) —— 核心部分
status: on。代表开启了无线电发射。
mode: adhoc。网格网络的标准通信模式。
chanbw: 10 (MHz)。AREDN 常用窄带宽来提高信噪比和传输距离。
freq: 2427 (MHz)。工作的无线电频率。
azimuth: 360。天线朝向（正北）。
height: 30 (米)。天线架设的高度。
antenna: 天线参数，包含 15 dBi 增益和 120度 水平波束宽度。
5. 实时链路状态 (Link Info)
这部分显示谁正在连接这个节点：
链路 1 (DTD):
hostname: aa3e-rocket-eoc-sw。
linkType: DTD (Device To Device)。表示这两个设备通过网线直接相连（通常架在同一个塔上）。
链路 2 (RF):
hostname: w3afv-nanom2-1-upmer。
linkType: RF。表示这是通过无线电波连进来的远程节点。
signal: -75 (dBm)。信号强度，-75 属于中等稳定水平。
noise: -92 (dBm)。底噪。信号与底噪的差值（SNR）越大，速度越快。
6. 系统运行状态 (System Info)
uptime: 已连续运行 9 天 12 小时。
loads: 系统负载（1/5/15分钟平均值），0.27 表示 CPU 压力非常小。
freememory: 剩余内存 14MB。对于这类嵌入式设备，这属于正常运行范围。

### 2.1.3 该聚合 API 的数据价值

`out.json` 已足够支撑以下产物：

1. 节点主档库
2. 节点地图
3. 节点拓扑图
4. 设备画像分析
5. 区域覆盖分析
6. 链路类型分布分析
7. 固件版本分布分析
8. Supernode / Gateway 角色分析

## 2.2 节点本地 API：`/a/sysinfo`

官方文档确认，AREDN 节点本地提供 sysinfo API：

- `http://<nodename>.local.mesh/a/sysinfo`

旧地址：

- `http://<nodename>.local.mesh/cgi-bin/sysinfo.json`

说明：

- 旧地址会被重定向到新地址
- 这是节点侧原始数据接口
- 世界地图聚合数据本质上也是从节点信息汇总而来

### 2.2.1 基础 sysinfo 接口

请求示例：

```text
http://<nodename>.local.mesh/a/sysinfo
```

基础返回中通常包含：

1. 节点名称
2. API 版本
3. 经纬度和网格
4. 节点详情
5. 系统运行信息
6. 接口列表
7. 射频配置
8. 隧道计数

### 2.2.2 `hosts=1`

请求示例：

```text
http://<nodename>.local.mesh/a/sysinfo?hosts=1
```

返回会增加：

- `hosts`

示意：

```json
{
  "hosts": [
    {
      "name": "CALLSIGN-NODE-22",
      "ip": "10.22.22.22"
    },
    {
      "name": "CALLSIGN-VOIP-PHONE",
      "ip": "10.22.22.24"
    }
  ]
}
```

字段说明：

- `name`
  - Mesh 中可见的主机名或节点名

- `ip`
  - 对应主机 IP

价值：

- 可以发现节点后挂设备
- 可以区分网络节点和终端设备
- 可用于分析节点的设备承载能力

### 2.2.3 `services=1`

请求示例：

```text
http://<nodename>.local.mesh/a/sysinfo?services=1
```

返回会增加：

- `services`

示意：

```json
{
  "services": [
    {
      "name": "IperfSpeed",
      "ip": "10.2.174.80",
      "protocol": "tcp",
      "link": "http://MYCALL-NODE-81/iperfspeed"
    },
    {
      "name": "MeshChat",
      "ip": "10.2.174.82",
      "protocol": "tcp",
      "link": "http://MYCALL-RPI/meshchat"
    }
  ]
}
```

字段说明：

- `name`
  - 服务名称

- `ip`
  - 服务所在 IP

- `protocol`
  - 服务协议

- `link`
  - 服务访问链接

价值：

- 可以构建服务目录
- 可以分析服务类型分布
- 可以识别哪些节点更偏“服务节点”

### 2.2.4 `services_local=1`

请求示例：

```text
http://<nodename>.local.mesh/a/sysinfo?services_local=1
```

返回会增加：

- `services_local`

含义：

- 只返回当前查询节点自身提供的本地服务

价值：

- 适合识别节点角色
- 适合构建“节点 -> 本地服务”画像

### 2.2.5 `link_info=1`

请求示例：

```text
http://<nodename>.local.mesh/a/sysinfo?link_info=1
```

返回会增加更完整的：

- `link_info`

示意：

```json
{
  "link_info": {
    "10.22.22.22": {
      "hostname": "CALLSIGN-NODE-22",
      "linkType": "RF",
      "linkQuality": 0.9543,
      "neighborLinkQuality": 0.9748,
      "signal": -76,
      "noise": -95,
      "olsrInterface": "wlan0",
      "tx_rate": 6,
      "rx_rate": 4
    }
  }
}
```

字段说明：

- `hostname`
  - 邻接节点名称

- `linkType`
  - 链路类型

- `linkQuality`
  - 当前节点看出去的链路质量

- `neighborLinkQuality`
  - 邻居回看当前节点的链路质量

- `signal`
  - 信号强度

- `noise`
  - 噪声值

- `olsrInterface`
  - 路由使用接口

- `tx_rate`
  - 发送速率

- `rx_rate`
  - 接收速率

价值：

- 可做更细粒度链路评分
- 可做 RF 链路质量画像
- 可做拓扑稳定性分析

### 2.2.6 `lqm=1`

请求示例：

```text
http://<nodename>.local.mesh/a/sysinfo?lqm=1
```

返回会增加：

- `lqm`

该结构一般包含：

1. 当前 LQM 是否启用
2. LQM 配置
3. 每条链路的跟踪器状态
4. 路由可达性与 metric 信息

价值：

- 更适合深度网络质量分析
- 可做链路监控和历史分析

但从当前公开世界地图聚合结果看：

- 带 `lqm` 数据的节点极少

因此它更像增强能力，而不是初期主数据源。

## 3. API 的补充说明

## 3.1 最值得优先抓取的是 `out.json`

如果目标是快速接入 AREDN 作为第二数据源，最务实的优先级是：

1. `worldmap out.json`
2. 节点主档拆表
3. 链路关系拆表
4. 地图与拓扑建模
5. 后续再补单节点增强接口

原因：

- `out.json` 公开可访问
- 无需登录
- 已经是聚合结果
- 已包含节点、坐标、设备、拓扑、RF、隧道、运行信息

## 3.2 `out.json` 与单节点 API 的关系

可以把两者理解为：

1. `out.json`
   - 公开聚合快照
   - 适合做全网视角的数据采集

2. `/a/sysinfo`
   - 节点原始接口
   - 适合做单节点增强采集

推断：

- 世界地图数据大概率来自多个节点 sysinfo 数据的聚合
- `out.json` 是更适合“全网抓取”的入口
- `/a/sysinfo` 是更适合“局部深挖”的入口

## 3.3 当前没有发现“房间”类 API

本次调研没有发现以下结构：

1. 房间列表 API
2. 房间详情 API
3. 节点加入房间关系 API
4. 类似 conference / room / channel 的公开结构

因此，AREDN 不建议按“房间型数据源”建模。

## 3.4 适合构建的用户画像/节点画像能力

基于当前 API，AREDN 非常适合构建：

1. 节点基础画像
   - 节点名、位置、网格、首见时间、最近在线时间

2. 设备画像
   - 硬件、板卡、固件厂商、固件版本

3. 射频画像
   - 频段、信道、带宽、频率、天线、高度、方位角

4. 运维画像
   - uptime、load、free memory、接口规模、隧道数量

5. 拓扑画像
   - 邻居数、链路类型、链路质量、中心性、supernode 连接关系

6. 服务画像
   - 依赖 `services=1` / `services_local=1`

7. 终端设备画像
   - 依赖 `hosts=1`

## 3.5 初期接入建议

如果后续将 AREDN 接入当前采集框架，建议拆成以下子源：

1. `aredn_worldmap_nodes`
2. `aredn_worldmap_links`
3. `aredn_node_sysinfo`
4. `aredn_node_hosts`
5. `aredn_node_services`
6. `aredn_node_lqm`

建议的第一阶段目标：

1. 先抓 `out.json`
2. 建节点表
3. 建边表
4. 建地图和拓扑基础分析

建议的第二阶段目标：

1. 若具备访问节点 `.local.mesh` 的条件，再补抓 `sysinfo` 增强接口
2. 补服务发现、主机发现、链路质量等增强画像

## 3.6 当前调研结论

AREDN 是一个非常适合做“节点与链路画像”的公开数据源。

它的优势在于：

1. 有公开世界地图聚合 JSON
2. 有明确的节点地理坐标
3. 有较完整的拓扑关系
4. 有较丰富的设备与固件信息
5. 有进一步增强的节点本地 API

它的限制在于：

1. 没有房间结构
2. 服务与主机数据更依赖单节点增强接口
3. 如果无法访问 `.local.mesh`，则只能先使用聚合层数据

因此，AREDN 推荐定位为：

- 一个“节点目录 + 地图 + 拓扑 + 设备画像 + 服务增强”的数据源

不推荐定位为：

- 一个“房间 / 频道 / 会议室”数据源
