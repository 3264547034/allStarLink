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

    /**
     * 当前视口内源节点的连接数。
     */
    private Integer sourceDegree;

    /**
     * 当前视口内目标节点的连接数。
     */
    private Integer targetDegree;

    /**
     * 当前视口内边的排序权重。
     */
    private Integer edgeWeight;
}
