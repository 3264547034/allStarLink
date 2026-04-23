package com.allstarlink.dashboard.module.map.model.response;

import lombok.Data;

import java.util.List;

/**
 * 历史地图节点一跳关系响应。
 */
@Data
public class HistoryMapNodeEdgesResponse {

    private String batchNo;

    private String nodeId;

    private List<HistoryMapNodeResponse> nodes;

    private List<HistoryMapEdgeResponse> edges;

    private boolean degraded;
}
