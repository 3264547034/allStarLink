package com.allstarlink.dashboard.domain.node.model.response;

import lombok.Data;

import java.math.BigDecimal;
import java.time.LocalDateTime;

/**
 * BrandMeister 节点详情返回对象。
 *
 * @author Codex
 */
@Data
public class BrandMeisterNodeDetailResponse {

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
}
