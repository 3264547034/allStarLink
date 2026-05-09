package com.allstarlink.dashboard.module.node.model.response;

import lombok.Data;

/**
 * AREDN 节点详细信息响应。
 */
@Data
public class ArednNodeDetailInfoResponse implements NodeDetailInfo {

    /**
     * 节点 ID（节点名称）。
     */
    private String nodeId;

    /**
     * 节点类型。
     */
    private String nodeType = "aredn";

    /**
     * 节点名称。
     */
    private String name;

    /**
     * 呼号。
     */
    private String callsign;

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
     * 设备型号。
     */
    private String deviceModel;

    /**
     * 固件版本。
     */
    private String firmwareVersion;

    /**
     * RF 状态。
     */
    private String rfStatus;

    /**
     * 活跃隧道数量。
     */
    private Integer activeTunnelCount;

    /**
     * 是否为 Mesh 网关。
     */
    private Boolean meshGateway;

    /**
     * 是否为 Mesh 超级节点。
     */
    private Boolean meshSupernode;

    /**
     * 位置描述。
     */
    private String location;
}
