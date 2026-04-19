package com.allstarlink.dashboard.module.map.model.response;

import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.Data;

/**
 * 历史地图节点响应。
 */
@Data
public class HistoryMapNodeResponse {

    private String nodeId;

    private String bmDeviceType;

    private String callsign;

    private String location;

    private String country;

    private Integer connections;

    private Double longitude;

    private Double latitude;

    @JsonProperty("isPrimary")
    private boolean primary;
}
