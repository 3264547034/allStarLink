package com.allstarlink.dashboard.module.maptile.model.dto;

import lombok.Data;

/**
 * 拓扑缓存节点对象。
 */
@Data
public class MapTileTopologyNodeDto {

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
