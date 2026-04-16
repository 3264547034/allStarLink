package com.allstarlink.dashboard.domain.node.model.response;

import lombok.Data;

import java.math.BigDecimal;
import java.time.LocalDateTime;

/**
 * AllStarLink 节点详情返回对象。
 *
 * @author Codex
 */
@Data
public class AllStarLinkNodeDetailResponse {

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
    private String city;
    private Boolean active;
    private LocalDateTime lastSeen;
    private String nodeRank;
    private String mobilityType;
    private LocalDateTime firstSeenAt;
    private LocalDateTime createTime;
    private LocalDateTime updateTime;
    private BigDecimal latitude;
    private BigDecimal longitude;
    private String locationDesc;
    private Boolean mobile;
    private String appVersion;
    private Boolean bridge;
    private Boolean accessWebtransceiver;
    private String ipAddress;
    private BigDecimal timezoneOffset;
    private Boolean nnx;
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
}
