package com.allstarlink.dashboard.module.maptile.model.dto;

import lombok.Data;

import java.util.Map;

/**
 * 拓扑邻接索引缓存文件对象。
 */
@Data
public class MapTileTopologyAdjacencyCacheDto {

    private String source;

    private String batchNo;

    private String generatedAt;

    private Map<String, MapTileTopologyAdjacencyItemDto> nodes;
}
