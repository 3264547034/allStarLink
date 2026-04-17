package com.allstarlink.dashboard.module.map.dao.entity;

import lombok.Data;

import java.math.BigDecimal;

@Data
public class MapNodeDO {

    private String nodeId;

    private String source;

    private String sourceNodeId;

    private String name;

    private BigDecimal latitude;

    private BigDecimal longitude;

    private String onlineStatus;
}
