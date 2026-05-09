package com.allstarlink.dashboard.module.map.model.response;

import lombok.Data;

import java.util.List;

/**
 * 历史地图子图响应。
 */
@Data
public class HistoryMapSubgraphResponse {

    private String batchNo;

    private String nodeId;

    private String mode;

    private Integer hop;

    private List<HistoryMapNodeResponse> nodes;

    private List<HistoryMapEdgeResponse> edges;
}
