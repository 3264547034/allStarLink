package com.allstarlink.dashboard.module.map.model.response;

import lombok.Data;

/**
 * 历史地图批次项响应。
 */
@Data
public class HistoryMapBatchItemResponse {

    private String batchNo;

    private String label;

    private Boolean hasPoints;

    private Boolean hasEdges;

    private Boolean hasNeo4jData;

    private Boolean hasLocalTile;

    private String status;

    private String statusText;

    private Boolean selectable;
}
