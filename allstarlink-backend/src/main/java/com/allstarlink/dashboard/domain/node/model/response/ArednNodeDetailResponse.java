package com.allstarlink.dashboard.domain.node.model.response;

import lombok.Data;

import java.math.BigDecimal;
import java.time.LocalDateTime;

/**
 * AREDN 节点详情返回对象。
 *
 * @author Codex
 */
@Data
public class ArednNodeDetailResponse {

    private Long id;
    private String name;
    private String callsign;
    private Boolean online;
    private BigDecimal lat;
    private BigDecimal lon;
    private BigDecimal mlat;
    private BigDecimal mlon;
    private BigDecimal latitude;
    private BigDecimal longitude;
    private String gridsquare;
    private String country;
    private String continent;
    private String city;
    private LocalDateTime lastSeen;
    private LocalDateTime firstSeen;
    private String deviceModel;
    private String boardId;
    private String hardware;
    private String firmwareMfg;
    private String firmwareVersion;
    private Boolean meshGateway;
    private Boolean meshSupernode;
    private String description;
    private Integer activeTunnelCount;
    private Integer legacyTunnelCount;
    private Integer wireguardTunnelCount;
    private String rfStatus;
    private String rfMode;
    private String uptime;
    private String dtdlinkIp;
    private String freememory;
    private String nodeDetails;
    private String tunnels;
    private String meshrf;
    private String sysinfo;
    private String interfaces;
    private Long batchNo;
    private LocalDateTime createTime;
    private LocalDateTime updateTime;
}
