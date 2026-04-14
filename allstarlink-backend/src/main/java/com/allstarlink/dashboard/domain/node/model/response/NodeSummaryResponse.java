package com.allstarlink.dashboard.domain.node.model.response;

import lombok.Data;

import java.time.LocalDateTime;

@Data
public class NodeSummaryResponse {

    private String nodeId;

    private String source;

    private String sourceNodeId;

    private String name;

    private String callsign;

    private String country;

    private String city;

    private String onlineStatus;

    private LocalDateTime updateTime;
}
