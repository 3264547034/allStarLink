package com.allstarlink.dashboard.domain.node.dao.entity;

import lombok.Data;

import java.math.BigDecimal;
import java.time.LocalDateTime;

@Data
public class NodeDO {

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

    private String sourcePayloadRef;

    private String sourceAttributesJson;
}
