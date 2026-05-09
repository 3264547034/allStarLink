package com.allstarlink.dashboard.module.node.model.response;

import lombok.Data;

/**
 * AllStarLink 节点详细信息响应。
 */
@Data
public class AslNodeDetailInfoResponse implements NodeDetailInfo {

    /**
     * 节点 ID。
     */
    private String nodeId;

    /**
     * 节点类型。
     */
    private String nodeType = "allstarlink";

    /**
     * 呼号。
     */
    private String callsign;

    /**
     * 站点名称。
     */
    private String siteName;

    /**
     * 位置描述。
     */
    private String location;

    /**
     * 国家。
     */
    private String country;

    /**
     * 城市。
     */
    private String city;

    /**
     * 纬度。
     */
    private Double latitude;

    /**
     * 经度。
     */
    private Double longitude;

    /**
     * 频率。
     */
    private String frequency;

    /**
     * 亚音频。
     */
    private String tone;

    /**
     * 当前连接数。
     */
    private Integer connections;

    /**
     * 最后在线时间。
     */
    private String lastSeen;

    /**
     * 运行时长。
     */
    private String uptime;

    /**
     * 硬件类型。
     */
    private String hardware;

    /**
     * 所属组织。
     */
    private String affiliation;

    /**
     * 总按键次数。
     */
    private Long totalKeyups;

    /**
     * 总发射时长（格式化后的字符串，如 "72h 15m"）。
     */
    private String totalTxTime;

    /**
     * 是否活跃。
     */
    private Boolean isActive;

    /**
     * 是否为桥接节点。
     */
    private Boolean isBridge;

    /**
     * 节点等级。
     */
    private String nodeRank;
}
