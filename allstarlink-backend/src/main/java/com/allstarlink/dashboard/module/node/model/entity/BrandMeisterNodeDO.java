package com.allstarlink.dashboard.module.node.model.entity;

import lombok.Data;

import java.math.BigDecimal;
import java.time.LocalDateTime;

/**
 * BrandMeister 节点数据对象。
 *
 * @author Codex
 */
@Data
public class BrandMeisterNodeDO {

    private Long id;
    private Long batchNo;
    private Long nodeId;
    private String callsign;
    private Integer deviceType;
    private String hardware;
    private String firmware;
    private String terminalType;
    private String country;
    private String continent;
    private String city;
    private Boolean online;
    private String agent;
    private BigDecimal tx;
    private BigDecimal rx;
    private Integer colorcode;
    private Integer statusCode;
    private String statusText;
    private Integer masterId;
    private BigDecimal lat;
    private BigDecimal lon;
    private String website;
    private Integer pep;
    private Integer agl;
    private String priorityDescription;
    private String description;
    private String extra;
    private LocalDateTime createTime;
    private LocalDateTime updateTime;

    // 额外字段（用于不同查询场景）
    private Integer deviceId;
    private Double latitude;
    private Double longitude;
    private LocalDateTime lastSeen;
    private String name;
    private Integer talkgroupId;
}
