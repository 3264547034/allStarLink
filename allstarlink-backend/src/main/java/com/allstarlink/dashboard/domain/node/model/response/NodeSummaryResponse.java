package com.allstarlink.dashboard.domain.node.model.response;

import lombok.Data;

@Data
public class NodeSummaryResponse {

    private Long nodeId;

    private String source;

    private String sourceNodeId;

    private String name;

    private String onlineStatus;
}
