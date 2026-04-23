package com.allstarlink.dashboard.module.map.model.response;

import lombok.Data;

import java.util.List;

/**
 * 历史地图瓦片元信息响应。
 */
@Data
public class HistoryMapTileMetaResponse {

    private String batchNo;

    private String tileSetVersion;

    private String tileUrl;

    private String layerName;

    private Integer minZoom;

    private Integer maxZoom;

    private List<Double> defaultCenter;

    private Integer defaultZoom;
}
