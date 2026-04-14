package com.allstarlink.dashboard.domain.node.model.response;

import lombok.Data;

import java.math.BigDecimal;
import java.time.LocalDateTime;
import java.util.Map;

@Data
public class NodeDetailResponse {

    private String nodeId;

    private String source;

    private String sourceNodeId;

    private String name;

    private String callsign;

    private String country;

    private String city;

    private BigDecimal latitude;

    private BigDecimal longitude;

    private Boolean hasValidLocation;

    private String onlineStatus;

    private LocalDateTime lastSeen;

    private LocalDateTime updateTime;

    private Map<String, Object> sourceAttributes;
}
