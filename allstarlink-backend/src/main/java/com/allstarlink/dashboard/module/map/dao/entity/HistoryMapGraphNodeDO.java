package com.allstarlink.dashboard.module.map.dao.entity;

import lombok.Data;

/**
 * 历史地图图节点数据对象。
 */
@Data
public class HistoryMapGraphNodeDO {

    private String nodeId;

    private String bmDeviceType;

    private String callsign;

    private String location;

    private String country;

    private Integer connections;

    private Double longitude;

    private Double latitude;

    private Boolean primary;
}
