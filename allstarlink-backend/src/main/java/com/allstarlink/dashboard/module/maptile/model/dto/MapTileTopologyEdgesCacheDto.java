package com.allstarlink.dashboard.module.maptile.model.dto;

import lombok.Data;

import java.util.List;

/**
 * 拓扑边缓存文件对象。
 */
@Data
public class MapTileTopologyEdgesCacheDto {

    private String source;

    private String batchNo;

    private String generatedAt;

    private List<MapTileTopologyEdgeDto> edges;
}
