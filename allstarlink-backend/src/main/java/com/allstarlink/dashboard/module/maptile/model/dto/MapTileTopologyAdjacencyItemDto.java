package com.allstarlink.dashboard.module.maptile.model.dto;

import lombok.Data;

import java.util.List;

/**
 * 拓扑缓存邻接索引项。
 */
@Data
public class MapTileTopologyAdjacencyItemDto {

    private MapTileTopologyNodeDto node;

    private List<MapTileTopologyNodeDto> neighbors;

    private List<MapTileTopologyEdgeDto> edges;
}
