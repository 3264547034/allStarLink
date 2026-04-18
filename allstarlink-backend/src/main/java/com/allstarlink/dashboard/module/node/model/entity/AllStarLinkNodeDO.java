package com.allstarlink.dashboard.module.node.model.entity;

import lombok.Data;

import java.math.BigDecimal;
import java.time.LocalDateTime;

/**
 * AllStarLink 节点数据对象。
 *
 * @author Codex
 */
@Data
public class AllStarLinkNodeDO {

    private Integer nodeId;
    private String nodeType;
    private String callsign;
    private String frequency;
    private String tone;
    private String owner;
    private String affiliation;
    private String siteName;
    private String features;
    private String affiliationType;
    private String country;
    private String continent;
    private Boolean isActive;
    private LocalDateTime lastSeen;
    private String nodeRank;
    private String mobilityType;
    private LocalDateTime firstSeenAt;
    private LocalDateTime createTime;
    private LocalDateTime updateTime;
    private BigDecimal latitude;
    private BigDecimal longitude;
    private String locationDesc;
    private Boolean isMobile;
    private String appVersion;
    private Boolean isBridge;
    private Boolean accessWebtransceiver;
    private String ipAddress;
    private BigDecimal timezoneOffset;
    private Boolean isNnx;
    private String hardwareType;
    private Long totalKeyups;
    private Long historyTotalKeyups;
    private Long totalTxTime;
    private Long historyTxTime;
    private BigDecimal avgTalkLength;
    private Boolean accessTelephoneportal;
    private Boolean accessFunctionlist;
    private Boolean accessReverseautopatch;
    private Long seqno;
    private Integer timeout;
    private Long apprptuptime;
    private Integer totalexecdcommands;
    private Long maxUptime;
    private Integer currentLinkCount;
    private String city;
}
