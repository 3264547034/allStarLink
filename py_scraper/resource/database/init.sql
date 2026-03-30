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
) ENGINE=InnoDB AUTO_INCREMENT=112 DEFAULT CHARSET=utf8mb4 COMMENT='Aredn在线节点数量统计表';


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
  `lastseen` bigint(20) DEFAULT NULL COMMENT '节点最近上线时间戳',
  `firstseen` bigint(20) DEFAULT NULL COMMENT '节点首次上线时间戳',
  `create_time` datetime DEFAULT CURRENT_TIMESTAMP COMMENT '记录创建时间',
  `update_time` datetime DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '记录更新时间',
  `batch_no` bigint(20) DEFAULT NULL COMMENT '爬取批次',
  PRIMARY KEY (`id`),
  KEY `idx_callsign` (`callsign`),
  KEY `idx_lastseen` (`lastseen`),
  KEY `idx_ods_aredn_node_online_details_batch_no` (`batch_no`)
) ENGINE=InnoDB AUTO_INCREMENT=180240 DEFAULT CHARSET=utf8mb4 COMMENT='AREDN节点在线详情原始数据层';


-- allStarLink.ods_asl_node_online_count definition

CREATE TABLE `ods_asl_node_online_count` (
  `id` bigint(20) NOT NULL AUTO_INCREMENT COMMENT '自增主键',
  `count` int(11) NOT NULL DEFAULT '0' COMMENT '在线节点数量',
  `timestamp` datetime NOT NULL COMMENT '数据统计业务时间戳',
  `createTime` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '记录入库时间',
  `updateTime` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '记录最后更新时间',
  PRIMARY KEY (`id`),
  KEY `idx_timestamp` (`timestamp`)
) ENGINE=InnoDB AUTO_INCREMENT=197 DEFAULT CHARSET=utf8mb4 COMMENT='AllStarLink在线节点数量统计表';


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
) ENGINE=InnoDB AUTO_INCREMENT=2101163 DEFAULT CHARSET=utf8mb4 COMMENT='AllStarLink在线节点概览表';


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
  `links` json DEFAULT NULL COMMENT '节点之间的连接方式',
  `port` varchar(10) DEFAULT NULL COMMENT '节点服务器端口',
  `batch_no` bigint(20) DEFAULT NULL COMMENT '爬取批次号(格式:时间戳(yyyymmddHH)序号(从1开始))',
  PRIMARY KEY (`id`),
  KEY `idx_node_id` (`node_id`)
) ENGINE=InnoDB AUTO_INCREMENT=325994 DEFAULT CHARSET=utf8mb4 COMMENT='在线节点详情表ODS层';