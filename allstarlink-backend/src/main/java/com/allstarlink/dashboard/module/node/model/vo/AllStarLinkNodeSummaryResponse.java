package com.allstarlink.dashboard.module.node.model.vo;

import lombok.Data;

import java.time.LocalDateTime;

/**
 * AllStarLink 节点列表返回对象。
 *
 * @author Melody
 */
@Data
public class AllStarLinkNodeSummaryResponse {

    private Integer nodeId;

    private String nodeType;

    private String callsign;

    private String frequency;

    private String tone;

    private String siteName;

    private String country;

    private String city;

    private Boolean active;

    private LocalDateTime lastSeen;

    private Integer currentLinkCount;

    private LocalDateTime updateTime;
}
