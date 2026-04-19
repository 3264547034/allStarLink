package com.allstarlink.dashboard.module.map.support;

import com.allstarlink.dashboard.framework.errorcode.BaseErrorCode;
import com.allstarlink.dashboard.framework.exception.BusinessException;
import com.allstarlink.dashboard.module.map.enums.MapSourceEnum;
import com.allstarlink.dashboard.module.maptile.model.dto.MapTileTopologyAdjacencyCacheDto;
import com.allstarlink.dashboard.module.maptile.model.dto.MapTileTopologyAdjacencyItemDto;
import com.allstarlink.dashboard.module.maptile.model.dto.MapTileTopologyEdgesCacheDto;
import com.allstarlink.dashboard.module.maptile.support.TilePathResolver;
import com.fasterxml.jackson.databind.ObjectMapper;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Component;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;

/**
 * 历史地图拓扑缓存读取器。
 */
@Component
@RequiredArgsConstructor
public class HistoryMapTopologyCacheReader {

    private final ObjectMapper objectMapper;

    private final TilePathResolver tilePathResolver;

    /**
     * 读取指定批次的全量边缓存。
     *
     * @param batchNo 小时级批次号
     * @return 全量边缓存
     */
    public MapTileTopologyEdgesCacheDto readEdgesCache(MapSourceEnum source, String batchNo) {
        return readCache(tilePathResolver.resolveTopologyEdgesPath(source, batchNo), MapTileTopologyEdgesCacheDto.class);
    }

    /**
     * 读取指定批次的邻接索引缓存。
     *
     * @param batchNo 小时级批次号
     * @return 邻接索引缓存
     */
    public MapTileTopologyAdjacencyCacheDto readAdjacencyCache(MapSourceEnum source, String batchNo) {
        return readCache(tilePathResolver.resolveTopologyAdjacencyPath(source, batchNo), MapTileTopologyAdjacencyCacheDto.class);
    }

    /**
     * 读取指定节点的一跳邻接索引项。
     *
     * @param batchNo 小时级批次号
     * @param nodeId  节点 ID
     * @return 邻接索引项
     */
    public MapTileTopologyAdjacencyItemDto readAdjacencyItem(MapSourceEnum source, String batchNo, String nodeId) {
        MapTileTopologyAdjacencyCacheDto cacheDto = readAdjacencyCache(source, batchNo);
        MapTileTopologyAdjacencyItemDto itemDto = cacheDto.getNodes() == null ? null : cacheDto.getNodes().get(nodeId);
        if (itemDto == null) {
            throw new BusinessException(BaseErrorCode.NOT_FOUND, "指定节点在拓扑缓存中不存在");
        }
        return itemDto;
    }

    private <T> T readCache(Path path, Class<T> targetClass) {
        if (path == null || !Files.exists(path)) {
            throw new BusinessException(BaseErrorCode.NOT_FOUND, "指定批次的拓扑缓存文件不存在: " + path);
        }

        try {
            return objectMapper.readValue(path.toFile(), targetClass);
        } catch (IOException exception) {
            throw new BusinessException(BaseErrorCode.SERVICE_ERROR, "读取拓扑缓存文件失败: " + path);
        }
    }
}
