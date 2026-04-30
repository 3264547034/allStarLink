-- allStarLink.dim_aredn_nodes_detail definition

CREATE TABLE `dim_aredn_nodes_detail` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT COMMENT '自增主键',
  `name` varchar(100) NOT NULL COMMENT 'AREDN 节点名称',
  `callsign` varchar(50) DEFAULT NULL COMMENT '节点呼号，从节点名称或原始数据中提取',
  `online` tinyint(1) NOT NULL DEFAULT '0' COMMENT '在线状态，1=在线，0=离线',
  `lat` double DEFAULT NULL COMMENT '节点管理员配置的纬度',
  `lon` double DEFAULT NULL COMMENT '节点管理员配置的经度',
  `mlat` double DEFAULT NULL COMMENT '地图展示或测量修正后的纬度',
  `mlon` double DEFAULT NULL COMMENT '地图展示或测量修正后的经度',
  `gridsquare` varchar(50) DEFAULT NULL COMMENT '梅登海德网格定位编码',
  `country` varchar(100) DEFAULT NULL COMMENT '国家或地区代码/名称，来自地理增强结果',
  `continent` varchar(50) DEFAULT NULL COMMENT '所属大洲，来自地理增强结果',
  `city` varchar(100) DEFAULT NULL COMMENT '城市，来自地理增强结果',
  `lastseen` bigint(20) DEFAULT NULL COMMENT '节点最近一次被聚合系统看到的 Unix 时间戳（秒）',
  `firstseen` bigint(20) DEFAULT NULL COMMENT '节点首次被聚合系统看到的 Unix 时间戳（秒）',
  `device_model` varchar(200) DEFAULT NULL COMMENT '设备型号，对应 node_details.model',
  `board_id` varchar(200) DEFAULT NULL COMMENT '硬件板卡标识，对应 node_details.board_id，存在脏数据需后续标准化',
  `hardware` varchar(200) DEFAULT NULL COMMENT '硬件名称，对应 node_details.hardware',
  `firmware_mfg` varchar(50) DEFAULT NULL COMMENT '固件厂商或来源，对应 node_details.firmware_mfg',
  `firmware_version` varchar(100) DEFAULT NULL COMMENT '固件版本号，对应 node_details.firmware_version',
  `mesh_gateway` tinyint(1) DEFAULT NULL COMMENT '是否具备 Mesh 网关属性，来源 node_details.mesh_gateway',
  `mesh_supernode` tinyint(1) DEFAULT NULL COMMENT '是否为 Supernode，来源 node_details.mesh_supernode',
  `description` varchar(500) DEFAULT NULL COMMENT '节点描述信息，对应 node_details.description',
  `active_tunnel_count` int(11) DEFAULT NULL COMMENT '当前活跃隧道数量，对应 tunnels.active_tunnel_count',
  `legacy_tunnel_count` int(11) DEFAULT NULL COMMENT 'Legacy 隧道数量，对应 tunnels.legacy_tunnel_count',
  `wireguard_tunnel_count` int(11) DEFAULT NULL COMMENT 'WireGuard 隧道数量，对应 tunnels.wireguard_tunnel_count',
  `rf_status` varchar(20) DEFAULT NULL COMMENT '射频状态，对应 meshrf.status，如 on/off',
  `rf_mode` varchar(50) DEFAULT NULL COMMENT '射频工作模式，对应 meshrf.mode',
  `uptime` varchar(100) DEFAULT NULL COMMENT '节点运行时长，对应 sysinfo.uptime',
  `dtdlink_ip` varchar(50) DEFAULT NULL COMMENT '节点虚拟桥接 IP，取自 interfaces 中 name=br-dtdlink 的 ip',
  `freememory` varchar(50) DEFAULT NULL COMMENT '剩余可用内存，对应 sysinfo.freememory',
  `node_details` json DEFAULT NULL COMMENT 'node_details 原始 JSON，便于追溯和后续扩展',
  `tunnels` json DEFAULT NULL COMMENT 'tunnels 原始 JSON，便于追溯和后续扩展',
  `meshrf` json DEFAULT NULL COMMENT 'meshrf 原始 JSON，便于追溯和后续扩展',
  `sysinfo` json DEFAULT NULL COMMENT 'sysinfo 原始 JSON，便于追溯和后续扩展',
  `interfaces` json DEFAULT NULL COMMENT '节点网络接口及 MAC/IP 原始信息',
  `batch_no` bigint(20) DEFAULT NULL COMMENT '采集批次号',
  `create_time` datetime DEFAULT CURRENT_TIMESTAMP COMMENT '记录创建时间',
  `update_time` datetime DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '记录最后更新时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_name` (`name`),
  KEY `idx_name` (`name`),
  KEY `idx_callsign` (`callsign`),
  KEY `idx_batch_no` (`batch_no`),
  KEY `idx_lastseen` (`lastseen`),
  KEY `idx_rf_status` (`rf_status`),
  KEY `idx_mesh_supernode` (`mesh_supernode`)
) ENGINE=InnoDB AUTO_INCREMENT=5187 DEFAULT CHARSET=utf8mb4 COMMENT='AREDN节点维度明细表';


-- allStarLink.dim_bm_cluster definition

CREATE TABLE `dim_bm_cluster` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT COMMENT '自增主键',
  `batch_no` bigint(20) NOT NULL COMMENT '最近更新批次号',
  `cluster_id` bigint(20) NOT NULL COMMENT '集群 ID',
  `name` varchar(200) DEFAULT NULL COMMENT '集群名称',
  `master_id` int(11) DEFAULT NULL COMMENT '所属服务器 ID',
  `country` varchar(16) DEFAULT NULL COMMENT '国家代码',
  `talkgroup` bigint(20) DEFAULT NULL COMMENT '集群本地房间号',
  `repeatersOnly` tinyint(4) NOT NULL DEFAULT '0' COMMENT '是否只允许中继节点接入，1=是，0=否',
  `connections` int(11) NOT NULL DEFAULT '0' COMMENT '设备连接数量',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '记录创建时间',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '记录更新时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_dim_bm_cluster_cluster_id` (`cluster_id`),
  KEY `idx_dim_bm_cluster_master_id` (`master_id`),
  KEY `idx_dim_bm_cluster_country` (`country`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='DIM层 BrandMeister 集群最新信息表';


-- allStarLink.dim_bm_device definition

CREATE TABLE `dim_bm_device` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT COMMENT '自增主键',
  `batch_no` bigint(20) NOT NULL COMMENT '最近更新批次号',
  `node_id` bigint(20) NOT NULL COMMENT '节点 ID，通常为 DMR ID',
  `callsign` varchar(50) DEFAULT NULL COMMENT '呼号',
  `device_type` tinyint(4) NOT NULL COMMENT '设备类型，1=repeater，2=hotspot，3=terminal',
  `hardware` varchar(100) DEFAULT NULL COMMENT '硬件类型，仅 repeater/hotspot 使用',
  `firmware` varchar(100) DEFAULT NULL COMMENT '固件版本，仅 repeater/hotspot 使用',
  `terminal_type` varchar(100) DEFAULT NULL COMMENT '终端类型，仅 terminal 使用',
  `country` varchar(16) DEFAULT NULL COMMENT '国家代码',
  `continent` varchar(32) DEFAULT NULL COMMENT '大洲',
  `city` varchar(100) DEFAULT NULL COMMENT '城市或位置描述',
  `online` tinyint(4) NOT NULL DEFAULT '1' COMMENT '是否在线，1=在线，0=离线',
  `agent` varchar(200) DEFAULT NULL COMMENT '客户端标识，仅 terminal 使用',
  `tx` decimal(10,4) DEFAULT NULL COMMENT '发射频率 MHz，仅 repeater/hotspot 使用',
  `rx` decimal(10,4) DEFAULT NULL COMMENT '接收频率 MHz，仅 repeater/hotspot 使用',
  `colorcode` tinyint(4) DEFAULT NULL COMMENT '颜色码，仅 repeater/hotspot 使用',
  `status_code` tinyint(4) DEFAULT NULL COMMENT '连接状态码，仅 repeater/hotspot 使用',
  `status_text` varchar(100) DEFAULT NULL COMMENT '连接状态文本，仅 repeater/hotspot 使用',
  `master_id` int(11) DEFAULT NULL COMMENT '服务器 ID',
  `lat` decimal(10,6) DEFAULT NULL COMMENT '纬度',
  `lon` decimal(10,6) DEFAULT NULL COMMENT '经度',
  `website` varchar(255) DEFAULT NULL COMMENT '公开网站',
  `pep` int(11) DEFAULT NULL COMMENT '发射功率线索字段',
  `agl` int(11) DEFAULT NULL COMMENT '天线离地高度线索字段',
  `priorityDescription` varchar(255) DEFAULT NULL COMMENT '简短说明',
  `description` text COMMENT '详细说明',
  `extra` json DEFAULT NULL COMMENT '额外信息 JSON，仅 hotspot/repeater 使用',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '记录创建时间',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '记录更新时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_dim_bm_device_type_node` (`device_type`,`node_id`),
  KEY `idx_dim_bm_device_master_id` (`master_id`),
  KEY `idx_dim_bm_device_callsign` (`callsign`),
  KEY `idx_dim_bm_device_country` (`country`),
  KEY `idx_dim_bm_device_online` (`online`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='DIM层 BrandMeister 三种设备最新信息表';


-- allStarLink.dim_bm_master definition

CREATE TABLE `dim_bm_master` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT COMMENT '自增主键',
  `batch_no` bigint(20) NOT NULL COMMENT '最近更新批次号',
  `master_id` int(11) NOT NULL COMMENT '服务器 ID',
  `country` varchar(16) DEFAULT NULL COMMENT '国家代码',
  `address` varchar(64) DEFAULT NULL COMMENT 'IP地址或主机地址',
  `connections` int(11) NOT NULL DEFAULT '0' COMMENT '设备连接数量',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '记录创建时间',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '记录更新时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_dim_bm_master_master_id` (`master_id`),
  KEY `idx_dim_bm_master_country` (`country`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='DIM层 BrandMeister 最新服务器信息表';


-- allStarLink.dim_bm_talkgroup definition

CREATE TABLE `dim_bm_talkgroup` (
                                    `id` bigint(20) NOT NULL AUTO_INCREMENT COMMENT '自增主键',
                                    `batch_no` bigint(20) NOT NULL COMMENT '最近更新批次号',
                                    `tg_id` bigint(20) NOT NULL COMMENT 'TalkGroup 房间号',
                                    `name` varchar(200) DEFAULT NULL COMMENT 'TalkGroup 名称',
                                    `connections` int(11) NOT NULL DEFAULT '0' COMMENT '设备连接数量',
                                    `country` varchar(16) DEFAULT NULL COMMENT '国家代码',
                                    `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '记录创建时间',
                                    `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '记录更新时间',
                                    `lat` double DEFAULT NULL COMMENT '模拟经纬度（用于地图展示）',
                                    `lon` double DEFAULT NULL COMMENT '模拟经纬度（用于地图展示）',
                                    PRIMARY KEY (`id`),
                                    UNIQUE KEY `uk_dim_bm_talkgroup_tg_id` (`tg_id`),
                                    KEY `idx_dim_bm_talkgroup_country` (`country`)
) ENGINE=InnoDB AUTO_INCREMENT=74475 DEFAULT CHARSET=utf8mb4 COMMENT='DIM层 BrandMeister 最新房间信息表';


-- allStarLink.dim_nodes definition

CREATE TABLE `dim_nodes` (
  `node_id` int(11) NOT NULL COMMENT '节点ID，主键',
  `node_type` varchar(20) NOT NULL COMMENT '节点所属系统类型：ALLSTARLINK/ECHOLINK/IRLP/WIRESX',
  `callsign` varchar(20) DEFAULT NULL,
  `frequency` varchar(50) DEFAULT NULL COMMENT '最新工作频率',
  `tone` varchar(20) DEFAULT NULL COMMENT '最新亚音',
  `owner` varchar(100) DEFAULT NULL,
  `affiliation` varchar(100) DEFAULT NULL,
  `site_name` varchar(100) DEFAULT NULL COMMENT '最新物理站点名称',
  `features` varchar(100) DEFAULT NULL COMMENT '最新功能标签',
  `affiliation_type` varchar(20) DEFAULT NULL COMMENT '组织类型：Personal/Club/System',
  `country` varchar(100) DEFAULT NULL,
  `continent` varchar(50) DEFAULT NULL,
  `is_active` tinyint(1) DEFAULT NULL COMMENT '当前是否在线',
  `last_seen` datetime DEFAULT NULL COMMENT '最后一次在线时间',
  `node_rank` varchar(20) DEFAULT NULL COMMENT '节点等级：Core/Active/Transient',
  `mobility_type` varchar(20) DEFAULT NULL COMMENT '移动属性：Fixed(固定)/Mobile(移动)',
  `first_seen_at` datetime DEFAULT NULL COMMENT '节点首次入网时间',
  `create_time` datetime DEFAULT CURRENT_TIMESTAMP COMMENT '记录首次创建时间',
  `update_time` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '本记录最后更新时间',
  `latitude` double DEFAULT NULL COMMENT '最新纬度',
  `longitude` double DEFAULT NULL COMMENT '最新经纬',
  `location_desc` varchar(200) DEFAULT NULL COMMENT '原始位置描述文本',
  `is_mobile` tinyint(1) DEFAULT '0' COMMENT '是否为移动节点（根据DWD位移历史判定）',
  `app_version` varchar(20) DEFAULT NULL COMMENT 'ASL软件版本',
  `is_bridge` tinyint(1) DEFAULT '0' COMMENT '是否为数字网关/桥接器',
  `access_webtransceiver` tinyint(1) DEFAULT '0' COMMENT '是否支持网页收发',
  `ip_address` varchar(45) DEFAULT NULL COMMENT '最后报告的IP地址',
  `timezone_offset` decimal(3,1) DEFAULT NULL COMMENT '时区偏移量',
  `is_nnx` tinyint(1) DEFAULT '0' COMMENT '是否使用NNX协议',
  `hardware_type` varchar(50) DEFAULT NULL COMMENT '硬件类型预测(根据OS/版本猜测)',
  `total_keyups` bigint(20) DEFAULT '0' COMMENT '本次在线累积ptt次数',
  `history_total_keyups` bigint(20) DEFAULT '0' COMMENT '历史累积ptt次数',
  `total_tx_time` bigint(20) DEFAULT '0' COMMENT '本次在线累积发射时长',
  `history_tx_time` bigint(20) DEFAULT '0' COMMENT '历史累积发射时长',
  `avg_talk_length` decimal(10,2) DEFAULT '0.00' COMMENT '平均单次通话时长',
  `access_telephoneportal` tinyint(1) DEFAULT '0' COMMENT '是否支持电话网关接入',
  `access_functionlist` tinyint(1) DEFAULT '0' COMMENT '是否支持远程功能列表查询',
  `access_reverseautopatch` tinyint(1) DEFAULT '0' COMMENT '是否允许反向自动拨号',
  `seqno` bigint(20) DEFAULT '0' COMMENT '上报序号',
  `timeout` int(11) DEFAULT '0' COMMENT '发射限时中断次数',
  `apprptuptime` bigint(20) DEFAULT '0' COMMENT '本次在线时长',
  `totalexecdcommands` int(11) DEFAULT '0' COMMENT '本次在线执行命令行次数',
  `max_uptime` bigint(20) DEFAULT '0' COMMENT '历史最大连续在线时长(秒)',
  `current_link_count` int(11) DEFAULT '0' COMMENT '当前实时连接数',
  `city` varchar(100) DEFAULT NULL COMMENT '城市(国际代码)',
  PRIMARY KEY (`node_id`,`node_type`),
  KEY `idx_geo` (`latitude`,`longitude`),
  KEY `idx_app_version` (`app_version`),
  KEY `idx_is_bridge` (`is_bridge`),
  KEY `idx_keyups` (`total_keyups`),
  KEY `idx_link_count` (`current_link_count`),
  KEY `idx_node_type` (`node_type`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;


-- allStarLink.dwd_asl_transmission_session_fact definition

CREATE TABLE `dwd_asl_transmission_session_fact` (
  `session_id` varchar(64) NOT NULL COMMENT 'MD5(node_id + start_time)',
  `node_id` int(11) NOT NULL,
  `start_time` datetime NOT NULL,
  `end_time` datetime NOT NULL,
  `duration_sec` int(11) DEFAULT NULL,
  `is_interrupted` tinyint(1) DEFAULT '0' COMMENT '采样是否缺失',
  `created_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`session_id`),
  KEY `idx_dwd_session_node_time` (`node_id`,`start_time`),
  KEY `idx_dwd_time_range` (`start_time`,`end_time`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;


-- allStarLink.dwd_node_events_fact definition

CREATE TABLE `dwd_node_events_fact` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT COMMENT '自增主键，唯一标识',
  `node_id` int(11) NOT NULL COMMENT 'AllStarLink节点ID',
  `event_type` varchar(50) NOT NULL COMMENT '事件类型: status_change(上线下线), geo_move(地理位移), info_update(属性变更)',
  `attr_name` varchar(50) NOT NULL COMMENT '具体变更的属性字段名，如: is_active, coordinates, affiliation',
  `old_value` text COMMENT '变更前的值，地理位移存旧坐标，状态变更存旧状态',
  `new_value` text COMMENT '变更后的值，地理位移存新坐标，状态变更存新状态',
  `event_time` datetime NOT NULL COMMENT '事件实际发生时间（取自ODS爬取批次时间）',
  `create_time` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '数据入库时间',
  `update_time` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '记录更新时间',
  PRIMARY KEY (`id`),
  KEY `idx_node_time` (`node_id`,`event_time`) COMMENT '用于查询指定节点的时间线轨迹',
  KEY `idx_event_type` (`event_type`) COMMENT '用于统计各类事件的发生频率',
  KEY `idx_event_time` (`event_time`) COMMENT '用于按时间段进行全局数据挖掘'
) ENGINE=InnoDB AUTO_INCREMENT=5135 DEFAULT CHARSET=utf8mb4 COMMENT='DWD层-节点状态变更事实表：记录节点上线下线、位置漂移等所有动态行为';


-- allStarLink.dws_node_activity_daily_agg definition

CREATE TABLE `dws_node_activity_daily_agg` (
  `summary_date` date NOT NULL COMMENT '汇总日期',
  `node_id` int(11) NOT NULL COMMENT '节点ID',
  `total_tx_count` int(11) DEFAULT '0' COMMENT '当日发言次数',
  `total_duration_sec` int(11) DEFAULT '0' COMMENT '当日累计发言时长',
  `avg_duration_sec` decimal(10,2) DEFAULT NULL COMMENT '平均每次发言时长',
  `peak_hour` int(11) DEFAULT NULL COMMENT '当日发言最频繁的小时 (0-23)',
  `last_active_at` datetime DEFAULT NULL COMMENT '当日最后活跃时间',
  PRIMARY KEY (`summary_date`,`node_id`),
  KEY `idx_dws_total_duration` (`total_duration_sec`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;


-- allStarLink.ods_aredn_node_online_count definition

CREATE TABLE `ods_aredn_node_online_count` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT COMMENT '自增主键',
  `count` int(11) NOT NULL DEFAULT '0' COMMENT '在线节点数量',
  `timestamp` datetime NOT NULL COMMENT '数据统计业务时间戳',
  `createTime` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '记录入库时间',
  `updateTime` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '记录最后更新时间',
  PRIMARY KEY (`id`),
  KEY `idx_timestamp` (`timestamp`),
  KEY `idx_ods_aredn_node_online_count_timestamp` (`timestamp`)
) ENGINE=InnoDB AUTO_INCREMENT=202 DEFAULT CHARSET=utf8mb4 COMMENT='Aredn在线节点数量统计表';


-- allStarLink.ods_aredn_node_online_details definition

CREATE TABLE `ods_aredn_node_online_details` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT COMMENT '主键自增',
  `name` varchar(100) NOT NULL COMMENT '节点名称 (如: AA2CP-Brooklyn-NY-TUN)',
  `callsign` varchar(50) DEFAULT NULL COMMENT '节点呼号 (如: AA2CP)',
  `node_details` json DEFAULT NULL COMMENT '节点硬件/固件等细节 JSON',
  `tunnels` json DEFAULT NULL COMMENT '节点隧道统计数据 JSON',
  `lat` double DEFAULT NULL COMMENT '纬度 (管理员手动设置)',
  `lon` double DEFAULT NULL COMMENT '经度 (管理员手动设置)',
  `mlat` double DEFAULT NULL COMMENT '测量纬度 (设备 GPS/算法计算)',
  `mlon` double DEFAULT NULL COMMENT '测量经度 (设备 GPS/算法计算)',
  `gridsquare` varchar(50) DEFAULT NULL COMMENT '梅登海德网格定位编码 (如: FN30ap)',
  `meshrf` json DEFAULT NULL COMMENT '节点射频通信配置 JSON (频率/信道等)',
  `sysinfo` json DEFAULT NULL COMMENT '节点实时系统信息 JSON (负载/内存/Uptime)',
  `interfaces` json DEFAULT NULL COMMENT '节点网卡接口列表 JSON',
  `link_info` json DEFAULT NULL COMMENT '邻居节点连接拓扑信息 JSON',
  `connection_info` json DEFAULT NULL COMMENT '连接关系信息，用于 Neo4j 重建',
  `lastseen` bigint(20) DEFAULT NULL COMMENT '节点最近上线时间戳',
  `firstseen` bigint(20) DEFAULT NULL COMMENT '节点首次上线时间戳',
  `create_time` datetime DEFAULT CURRENT_TIMESTAMP COMMENT '记录创建时间',
  `update_time` datetime DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '记录更新时间',
  `batch_no` bigint(20) DEFAULT NULL COMMENT '爬取批次',
  PRIMARY KEY (`id`),
  KEY `idx_callsign` (`callsign`),
  KEY `idx_lastseen` (`lastseen`),
  KEY `idx_ods_aredn_node_online_details_batch_no` (`batch_no`)
) ENGINE=InnoDB AUTO_INCREMENT=413987 DEFAULT CHARSET=utf8mb4 COMMENT='AREDN节点在线详情原始数据层';


-- allStarLink.ods_asl_keyed_shot definition

CREATE TABLE `ods_asl_keyed_shot` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `batch_id` varchar(20) NOT NULL COMMENT '批次号，如 202405201000',
  `node_id` int(11) NOT NULL COMMENT '节点编号',
  `callsign` varchar(20) DEFAULT NULL COMMENT '呼号',
  `is_keyed` tinyint(4) DEFAULT '1' COMMENT '1:正在发射',
  `raw_site_info` text COMMENT '原始位置/备注信息',
  `shot_time` datetime NOT NULL COMMENT '采集时间',
  `created_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_ods_shot_node_time` (`node_id`,`shot_time`),
  KEY `idx_ods_batch_id` (`batch_id`)
) ENGINE=InnoDB AUTO_INCREMENT=103 DEFAULT CHARSET=utf8mb4;


-- allStarLink.ods_asl_node_online_count definition

CREATE TABLE `ods_asl_node_online_count` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT COMMENT '自增主键',
  `count` int(11) NOT NULL DEFAULT '0' COMMENT '在线节点数量',
  `timestamp` datetime NOT NULL COMMENT '数据统计业务时间戳',
  `createTime` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '记录入库时间',
  `updateTime` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '记录最后更新时间',
  PRIMARY KEY (`id`),
  KEY `idx_timestamp` (`timestamp`)
) ENGINE=InnoDB AUTO_INCREMENT=288 DEFAULT CHARSET=utf8mb4 COMMENT='AllStarLink在线节点数量统计表';


-- allStarLink.ods_asl_node_online_list definition

CREATE TABLE `ods_asl_node_online_list` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT COMMENT '主键自增',
  `node_id` int(11) NOT NULL COMMENT 'AllStarLink 节点ID',
  `batch_no` varchar(50) DEFAULT NULL COMMENT '数据抓取批次号',
  `callsign` varchar(50) DEFAULT NULL COMMENT '电台呼号',
  `frequency` varchar(50) DEFAULT NULL COMMENT '节点工作频率',
  `tone` varchar(50) DEFAULT NULL COMMENT '节点 CTCSS/DCS 亚音',
  `location` varchar(50) DEFAULT NULL COMMENT '城市/地区地址',
  `country` varchar(50) DEFAULT NULL COMMENT '国家/地区',
  `site_name` varchar(50) DEFAULT NULL COMMENT '物理站点名称',
  `affiliation` varchar(50) DEFAULT NULL COMMENT '所属组织/俱乐部',
  `connections` int(11) DEFAULT '0' COMMENT '当前在线连接数',
  `latitude` float DEFAULT NULL COMMENT '纬度',
  `longitude` float DEFAULT NULL COMMENT '经度',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '记录创建时间',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '记录更新时间',
  PRIMARY KEY (`id`),
  KEY `idx_node_id` (`node_id`),
  KEY `idx_callsign` (`callsign`),
  KEY `idx_batch_no` (`batch_no`)
) ENGINE=InnoDB AUTO_INCREMENT=3120993 DEFAULT CHARSET=utf8mb4 COMMENT='AllStarLink在线节点概览表';


-- allStarLink.ods_asl_nodes_snapshot definition

CREATE TABLE `ods_asl_nodes_snapshot` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `batch_id` varchar(20) NOT NULL COMMENT '爬取批次ID，建议格式YYYYMMDDHHMM',
  `node_id` int(11) NOT NULL,
  `owner` varchar(100) DEFAULT NULL,
  `callsign` varchar(20) DEFAULT NULL,
  `frequency` varchar(50) DEFAULT NULL,
  `tone` varchar(20) DEFAULT NULL,
  `location` varchar(200) DEFAULT NULL,
  `site` varchar(100) DEFAULT NULL,
  `affiliation` varchar(100) DEFAULT NULL,
  `last_seen` datetime DEFAULT NULL,
  `features` varchar(100) DEFAULT NULL,
  `created_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  `latitude` double DEFAULT NULL,
  `longitude` double DEFAULT NULL,
  `country` varchar(100) DEFAULT NULL COMMENT '所属国家',
  `continent` varchar(50) DEFAULT NULL COMMENT '所属大洲',
  `is_active` tinyint(1) NOT NULL DEFAULT '1',
  PRIMARY KEY (`id`),
  UNIQUE KEY `node_id_unique` (`id`,`node_id`),
  KEY `idx_node_id_active` (`node_id`,`is_active`),
  KEY `idx_created_at` (`created_at`),
  KEY `idx_batch_id` (`batch_id`)
) ENGINE=InnoDB AUTO_INCREMENT=7394433 DEFAULT CHARSET=utf8;


-- allStarLink.ods_bm_cluster_all_1h definition

CREATE TABLE `ods_bm_cluster_all_1h` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT COMMENT '自增主键',
  `batch_no` bigint(20) NOT NULL COMMENT '批次号',
  `snapshot_time` datetime NOT NULL COMMENT '业务快照时间',
  `cluster_id` bigint(20) NOT NULL COMMENT '集群 ID',
  `name` varchar(200) DEFAULT NULL COMMENT '集群名称',
  `master_id` int(11) DEFAULT NULL COMMENT '所属服务器 ID',
  `country` varchar(16) DEFAULT NULL COMMENT '国家代码',
  `talkgroup` bigint(20) DEFAULT NULL COMMENT '集群本地房间号',
  `repeatersOnly` tinyint(4) NOT NULL DEFAULT '0' COMMENT '是否只允许中继节点接入，1=是，0=否',
  `connections` int(11) NOT NULL DEFAULT '0' COMMENT '设备连接数量',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '记录创建时间',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '记录更新时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_ods_bm_cluster_batch_cluster` (`batch_no`,`cluster_id`),
  KEY `idx_ods_bm_cluster_snapshot_time` (`snapshot_time`),
  KEY `idx_ods_bm_cluster_master_id` (`master_id`),
  KEY `idx_ods_bm_cluster_country` (`country`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='ODS层 BrandMeister 集群每小时全量快照表';


-- allStarLink.ods_bm_device_all_1h definition

CREATE TABLE `ods_bm_device_all_1h` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT COMMENT '自增主键',
  `batch_no` bigint(20) NOT NULL COMMENT '批次号',
  `snapshot_time` datetime NOT NULL COMMENT '业务快照时间',
  `node_id` bigint(20) NOT NULL COMMENT '节点 ID，通常为 DMR ID',
  `callsign` varchar(50) DEFAULT NULL COMMENT '呼号',
  `device_type` tinyint(4) NOT NULL COMMENT '设备类型，1=repeater，2=hotspot，3=terminal',
  `hardware` varchar(100) DEFAULT NULL COMMENT '硬件类型，仅 repeater/hotspot 使用',
  `firmware` varchar(100) DEFAULT NULL COMMENT '固件版本，仅 repeater/hotspot 使用',
  `terminal_type` varchar(100) DEFAULT NULL COMMENT '终端类型，仅 terminal 使用',
  `agent` varchar(200) DEFAULT NULL COMMENT '客户端标识，仅 terminal 使用',
  `tx` decimal(10,4) DEFAULT NULL COMMENT '发射频率 MHz，仅 repeater/hotspot 使用',
  `rx` decimal(10,4) DEFAULT NULL COMMENT '接收频率 MHz，仅 repeater/hotspot 使用',
  `colorcode` tinyint(4) DEFAULT NULL COMMENT '颜色码，仅 repeater/hotspot 使用',
  `status_code` tinyint(4) DEFAULT NULL COMMENT '连接状态码，仅 repeater/hotspot 使用',
  `status_text` varchar(100) DEFAULT NULL COMMENT '连接状态文本，仅 repeater/hotspot 使用',
  `master_id` int(11) DEFAULT NULL COMMENT '服务器 ID',
  `country` varchar(16) DEFAULT NULL COMMENT '国家代码',
  `lat` decimal(10,6) DEFAULT NULL COMMENT '纬度',
  `lon` decimal(10,6) DEFAULT NULL COMMENT '经度',
  `city` varchar(100) DEFAULT NULL COMMENT '城市或位置描述',
  `website` varchar(255) DEFAULT NULL COMMENT '公开网站',
  `pep` int(11) DEFAULT NULL COMMENT '发射功率线索字段',
  `agl` int(11) DEFAULT NULL COMMENT '天线离地高度线索字段',
  `priorityDescription` varchar(255) DEFAULT NULL COMMENT '简短说明',
  `description` text COMMENT '详细说明',
  `extra` json DEFAULT NULL COMMENT '额外信息 JSON，仅 hotspot/repeater 使用',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '记录创建时间',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '记录更新时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_ods_bm_device_batch_type_node` (`batch_no`,`device_type`,`node_id`),
  KEY `idx_ods_bm_device_snapshot_time` (`snapshot_time`),
  KEY `idx_ods_bm_device_master_id` (`master_id`),
  KEY `idx_ods_bm_device_callsign` (`callsign`),
  KEY `idx_ods_bm_device_country` (`country`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='ODS层 BrandMeister 三种在线设备每小时全量快照表';


-- allStarLink.ods_bm_device_online_count_all_1h definition

CREATE TABLE `ods_bm_device_online_count_all_1h` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT COMMENT '自增主键',
  `batch_no` bigint(20) NOT NULL COMMENT '批次号',
  `snapshot_time` datetime NOT NULL COMMENT '业务快照时间',
  `device_type` tinyint(4) NOT NULL COMMENT '设备类型，1=repeater，2=hotspot，3=terminal',
  `count` int(11) NOT NULL DEFAULT '0' COMMENT '在线数量',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '记录创建时间',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '记录更新时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_ods_bm_device_online_count_batch_type` (`batch_no`,`device_type`),
  KEY `idx_ods_bm_device_online_count_snapshot_time` (`snapshot_time`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='ODS层 BrandMeister 三种在线设备在线数量每小时快照表';


-- allStarLink.ods_bm_master_all_1h definition

CREATE TABLE `ods_bm_master_all_1h` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT COMMENT '自增主键',
  `batch_no` bigint(20) NOT NULL COMMENT '批次号',
  `snapshot_time` datetime NOT NULL COMMENT '业务快照时间',
  `master_id` int(11) NOT NULL COMMENT '服务器 ID',
  `country` varchar(16) DEFAULT NULL COMMENT '国家代码',
  `address` varchar(64) DEFAULT NULL COMMENT 'IP地址或主机地址',
  `connections` int(11) NOT NULL DEFAULT '0' COMMENT '设备连接数量',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '记录创建时间',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '记录更新时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_ods_bm_master_batch_master` (`batch_no`,`master_id`),
  KEY `idx_ods_bm_master_snapshot_time` (`snapshot_time`),
  KEY `idx_ods_bm_master_country` (`country`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='ODS层 BrandMeister 服务器每小时全量快照表';


-- allStarLink.ods_bm_talkgroup_all_1h definition

CREATE TABLE `ods_bm_talkgroup_all_1h` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT COMMENT '自增主键',
  `batch_no` bigint(20) NOT NULL COMMENT '批次号',
  `snapshot_time` datetime NOT NULL COMMENT '业务快照时间',
  `tg_id` bigint(20) NOT NULL COMMENT 'TalkGroup 房间号',
  `name` varchar(200) DEFAULT NULL COMMENT 'TalkGroup 名称',
  `connections` int(11) NOT NULL DEFAULT '0' COMMENT '设备连接数量',
  `country` varchar(16) DEFAULT NULL COMMENT '国家代码',
  `connection_info` json DEFAULT NULL COMMENT '连接关系信息，用于 Neo4j 重建',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '记录创建时间',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '记录更新时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_ods_bm_talkgroup_batch_tg` (`batch_no`,`tg_id`),
  KEY `idx_ods_bm_talkgroup_snapshot_time` (`snapshot_time`),
  KEY `idx_ods_bm_talkgroup_country` (`country`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='ODS层 BrandMeister 房间号每小时全量快照表';


-- allStarLink.ods_bm_talkgroup_device_relation_all_1h definition

CREATE TABLE `ods_bm_talkgroup_device_relation_all_1h` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT COMMENT '自增主键',
  `batch_no` bigint(20) NOT NULL COMMENT '批次号',
  `snapshot_time` datetime NOT NULL COMMENT '业务快照时间',
  `tg_id` bigint(20) NOT NULL COMMENT 'TalkGroup 房间号',
  `device_id` bigint(20) NOT NULL COMMENT '设备ID',
  `slot` int(11) NOT NULL DEFAULT '-1' COMMENT '时隙，未知为 -1',
  `relation_type` varchar(64) NOT NULL DEFAULT 'BM_DEVICE_ACTIVE_ON_TG' COMMENT '关系类型',
  `source` varchar(32) NOT NULL DEFAULT 'brandmeister' COMMENT '数据源',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '记录创建时间',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '记录更新时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_ods_bm_tg_device_batch` (`batch_no`,`tg_id`,`device_id`,`slot`),
  KEY `idx_ods_bm_tg_device_batch_tg` (`batch_no`,`tg_id`),
  KEY `idx_ods_bm_tg_device_batch_device` (`batch_no`,`device_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='ODS层 BrandMeister TalkGroup 设备关系每小时快照表';


-- allStarLink.ods_nodes_details definition

CREATE TABLE `ods_nodes_details` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT,
  `node_id` int(11) NOT NULL COMMENT '节点ID，主键',
  `node_type` varchar(20) NOT NULL COMMENT '节点所属系统类型：ALLSTARLINK/ECHOLINK/IRLP/WIRESX',
  `callsign` varchar(20) DEFAULT NULL COMMENT '节点呼号，节点拥有者',
  `frequency` varchar(50) DEFAULT NULL COMMENT '最新工作频率',
  `tone` varchar(20) DEFAULT NULL COMMENT '节点亚音',
  `affiliation` varchar(100) DEFAULT NULL,
  `site_name` varchar(100) DEFAULT NULL COMMENT '最新物理站点名称',
  `is_active` tinyint(1) DEFAULT NULL COMMENT '当前是否在线',
  `last_seen` datetime DEFAULT NULL COMMENT '最后一次在线时间',
  `create_time` datetime DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_time` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `latitude` double DEFAULT NULL COMMENT '纬度',
  `longitude` double DEFAULT NULL COMMENT '经度',
  `app_version` varchar(100) DEFAULT NULL COMMENT 'ASL软件版本',
  `ip` varchar(45) DEFAULT NULL COMMENT 'IP地址',
  `timezone_offset` decimal(3,1) DEFAULT NULL COMMENT '时区偏移量',
  `is_nnx` tinyint(1) DEFAULT '0' COMMENT '是否使用NNX协议',
  `total_keyups` bigint(20) DEFAULT '0' COMMENT '本次在线累积ptt次数',
  `total_tx_time` bigint(20) DEFAULT '0' COMMENT '本次在线累积发射时长',
  `access_webtransceiver` tinyint(1) DEFAULT '0' COMMENT '是否支持网页收发',
  `access_telephoneportal` tinyint(1) DEFAULT '0' COMMENT '是否支持电话网关接入',
  `access_functionlist` tinyint(1) DEFAULT '0' COMMENT '是否支持远程功能列表查询',
  `access_reverseautopatch` tinyint(1) DEFAULT '0' COMMENT '是否允许反向自动拨号',
  `seqno` bigint(20) DEFAULT '0' COMMENT '上报序号',
  `timeout` int(11) DEFAULT '0' COMMENT '发射限时中断次数',
  `apprptuptime` bigint(20) DEFAULT '0' COMMENT '本次在线时长',
  `total_execd_commands` int(11) DEFAULT '0' COMMENT '本次在线执行命令行次数',
  `max_uptime` bigint(20) DEFAULT '0' COMMENT '历史最大连续在线时长(秒)',
  `current_link_count` int(11) DEFAULT '0' COMMENT '当前实时连接数',
  `linked_nodes` json DEFAULT NULL COMMENT '连接节点详情',
  `connection_info` json DEFAULT NULL COMMENT '连接关系信息，用于 Neo4j 重建',
  `links` json DEFAULT NULL COMMENT '节点之间的连接方式',
  `port` varchar(10) DEFAULT NULL COMMENT '节点服务器端口',
  `batch_no` bigint(20) DEFAULT NULL COMMENT '爬取批次号(格式:时间戳(yyyymmddHH)序号(从1开始))',
  PRIMARY KEY (`id`),
  KEY `idx_node_id` (`node_id`)
) ENGINE=InnoDB AUTO_INCREMENT=452944 DEFAULT CHARSET=utf8mb4 COMMENT='在线节点详情表ODS层';


-- allStarLink.neo4j_topology_task definition

CREATE TABLE `neo4j_topology_task` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT COMMENT '自增ID',
  `batch_no` bigint(20) NOT NULL COMMENT '批次号',
  `source` varchar(64) NOT NULL COMMENT '数据源',
  `name` varchar(128) NOT NULL COMMENT 'Neo4j 拓扑构建任务名称',
  `status` varchar(32) NOT NULL COMMENT '状态(SUCCESS/FAILED)',
  `error_message` text DEFAULT NULL COMMENT '错误信息(FAILED)',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_neo4j_topology_task_batch_source_name` (`batch_no`,`source`,`name`),
  KEY `idx_neo4j_topology_task_batch_no` (`batch_no`),
  KEY `idx_neo4j_topology_task_source_status` (`source`,`status`),
  KEY `idx_neo4j_topology_task_create_time` (`create_time`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='Neo4j拓扑构建任务日志表';
