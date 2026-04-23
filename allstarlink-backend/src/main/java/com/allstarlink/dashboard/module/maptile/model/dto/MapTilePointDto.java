package com.allstarlink.dashboard.module.maptile.model.dto;

import lombok.Data;

/**
 * 历史点切片数据传输对象。
 */
@Data
public class MapTilePointDto {

    private String source;

    private String nodeId;

    private String bmDeviceType;

    private String batchNo;

    private String callsign;

    private String frequency;

    private String tone;

    private String location;

    private String country;

    private String siteName;

    private String affiliation;

    private Integer connections;

    private Double latitude;

    private Double longitude;
}
