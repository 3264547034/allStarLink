package com.allstarlink.dashboard.module.map.dao.entity;

import lombok.Data;

/**
 * 历史地图关系边数据对象。
 */
@Data
public class HistoryMapGraphEdgeDO {

    private String sourceNodeId;

    private String targetNodeId;

    private Double sourceLng;

    private Double sourceLat;

    private Double targetLng;

    private Double targetLat;

    private String status;

    private String direction;

    private Boolean active;
}
