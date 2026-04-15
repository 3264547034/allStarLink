package com.allstarlink.dashboard.domain.node.model.response;

import lombok.Data;

import java.time.LocalDateTime;

/**
 * BrandMeister 节点列表返回对象。
 *
 * @author Codex
 */
@Data
public class BrandMeisterNodeSummaryResponse {

    private Long nodeId;
    private String callsign;
    private Integer deviceType;
    private String country;
    private String continent;
    private String city;
    private Boolean online;
    private Integer masterId;
    private LocalDateTime updateTime;
}
