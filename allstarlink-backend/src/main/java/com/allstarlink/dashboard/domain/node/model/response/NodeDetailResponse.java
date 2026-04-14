package com.allstarlink.dashboard.domain.node.model.response;

import lombok.Data;

@Data
public class NodeDetailResponse {

    private Long nodeId;

    private String source;

    private String sourceNodeId;

    private String name;

    private String onlineStatus;

    private String message;
}
