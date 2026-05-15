package com.allstarlink.dashboard.module.node.model.vo;

import lombok.Data;

import java.math.BigDecimal;
import java.time.LocalDateTime;

/**
 * AREDN 节点列表返回对象。
 *
 * @author Melody
 */
@Data
public class ArednNodeSummaryVo {

    private String name;
    private String callsign;
    private Boolean online;
    private String country;
    private String city;
    private BigDecimal latitude;
    private BigDecimal longitude;
    private LocalDateTime lastSeen;
    private String deviceModel;
    private String firmwareVersion;
    private String rfStatus;
    private Integer activeTunnelCount;
    private LocalDateTime updateTime;
}
