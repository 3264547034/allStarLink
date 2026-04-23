package com.allstarlink.dashboard.module.map.model.response;

import lombok.Data;

import java.util.List;

/**
 * 历史地图视口关系响应。
 */
@Data
public class HistoryMapViewportEdgesResponse {

    private String batchNo;

    private Integer zoom;

    private Integer limit;

    private boolean truncated;

    private boolean degraded;

    private List<HistoryMapEdgeResponse> edges;
}
