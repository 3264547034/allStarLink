package com.allstarlink.dashboard.module.map.model.response;

import lombok.Data;

/**
 * 历史地图高连接节点响应。
 */
@Data
public class HistoryMapTopNodeResponse {

    private String nodeId;

    private String bmDeviceType;

    private String callsign;

    private String name;

    private String country;

    private Integer connections;
}
