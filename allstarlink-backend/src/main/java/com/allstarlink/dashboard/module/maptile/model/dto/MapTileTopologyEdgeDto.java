package com.allstarlink.dashboard.module.maptile.model.dto;

import lombok.Data;

/**
 * 拓扑缓存边对象。
 */
@Data
public class MapTileTopologyEdgeDto {

    private String sourceNodeId;

    private String targetNodeId;

    private Double sourceLng;

    private Double sourceLat;

    private Double targetLng;

    private Double targetLat;

    private String sourceCallsign;

    private String targetCallsign;

    private Integer sourceConnections;

    private Integer targetConnections;

    private String status;

    private String direction;

    private Boolean active;
}
