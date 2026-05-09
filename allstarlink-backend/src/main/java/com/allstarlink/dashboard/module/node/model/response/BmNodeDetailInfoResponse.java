package com.allstarlink.dashboard.module.node.model.response;

import lombok.Data;

/**
 * BrandMeister 节点详细信息响应。
 */
@Data
public class BmNodeDetailInfoResponse implements NodeDetailInfo {

    /**
     * 节点 ID。
     */
    private String nodeId;

    /**
     * 节点类型（brandmeister-device 或 brandmeister-talkgroup）。
     */
    private String nodeType;

    /**
     * 呼号。
     */
    private String callsign;

    /**
     * 名称。
     */
    private String name;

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
     * 最后在线时间。
     */
    private String lastSeen;

    /**
     * 设备类型（repeater/hotspot/terminal）。
     */
    private String deviceType;

    /**
     * Master ID。
     */
    private Integer masterId;

    /**
     * 硬件信息。
     */
    private String hardware;

    /**
     * 固件版本。
     */
    private String firmware;

    /**
     * 是否在线。
     */
    private Boolean online;

    /**
     * Talkgroup ID（仅 TG 节点）。
     */
    private Integer talkgroupId;

    /**
     * 描述。
     */
    private String description;

    /**
     * 位置描述。
     */
    private String location;
}
