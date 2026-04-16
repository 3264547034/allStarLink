package com.allstarlink.dashboard.domain.map.model.response;

import lombok.Data;

import java.math.BigDecimal;

@Data
public class MapPointResponse {

    private String nodeId;

    private String source;

    private String sourceNodeId;

    private String name;

    private BigDecimal latitude;

    private BigDecimal longitude;

    private String onlineStatus;

    private String pointType;

    private Integer clusterCount;
}
