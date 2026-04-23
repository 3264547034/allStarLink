package com.allstarlink.dashboard.module.map.model.response;

import lombok.Data;

/**
 * 历史地图关系边响应。
 */
@Data
public class HistoryMapEdgeResponse {

    private String sourceNodeId;

    private String targetNodeId;

    private Double sourceLng;

    private Double sourceLat;

    private Double targetLng;

    private Double targetLat;

    private String status;

    private String direction;

    private Boolean active;

    private Integer sourceDegree;

    private Integer targetDegree;

    private Integer edgeWeight;
}
