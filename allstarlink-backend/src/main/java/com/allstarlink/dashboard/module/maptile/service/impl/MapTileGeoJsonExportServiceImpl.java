package com.allstarlink.dashboard.module.maptile.service.impl;

import com.allstarlink.dashboard.module.map.dao.entity.HistoryMapGraphNodeDO;
import com.allstarlink.dashboard.module.map.dao.repository.HistoryMapGraphRepository;
import com.allstarlink.dashboard.module.map.enums.MapSourceEnum;
import com.allstarlink.dashboard.module.maptile.converter.MapTileGeoJsonConverter;
import com.allstarlink.dashboard.module.maptile.model.dto.MapTilePointDto;
import com.allstarlink.dashboard.module.maptile.service.MapTileGeoJsonExportService;
import com.allstarlink.dashboard.module.maptile.support.GeoJsonWriter;
import com.allstarlink.dashboard.module.maptile.support.TilePathResolver;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;

import java.nio.file.Path;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

/**
 * GeoJSON 导出服务实现。
 */
@Service
@RequiredArgsConstructor
public class MapTileGeoJsonExportServiceImpl implements MapTileGeoJsonExportService {

    private final HistoryMapGraphRepository historyMapGraphRepository;

    private final MapTileGeoJsonConverter mapTileGeoJsonConverter;

    private final GeoJsonWriter geoJsonWriter;

    private final TilePathResolver tilePathResolver;

    @Override
    public List<MapTilePointDto> queryPoints(String source, String batchNo) {
        MapSourceEnum sourceEnum = MapSourceEnum.fromCode(source);
        // 1. 点数据改为直接从 Neo4j 读取，确保和拓扑缓存、关系边使用同一份图数据口径。
        // 2. 查询时已经在图仓储里按 source 限制 node_type，避免不同数据源节点混入。
        // 3. 最后统一映射为切片 DTO，保持 GeoJSON 转换器和切片链路不需要感知底层来源变化。
        return historyMapGraphRepository.listAllNodesByBatch(sourceEnum, batchNo).stream()
                .map(item -> toPointDto(sourceEnum, batchNo, item))
                .filter(item -> item.getLongitude() != null
                        && item.getLatitude() != null)
                .collect(Collectors.toList());
    }

    @Override
    public Path exportGeoJson(String source, String batchNo) {
        MapSourceEnum sourceEnum = MapSourceEnum.fromCode(source);
        List<MapTilePointDto> points = queryPoints(source, batchNo);
        if (points.isEmpty()) {
            throw new IllegalStateException("指定批次没有可用于切片的历史点数据");
        }

        // 1. 先把图数据库节点结果转换为标准 GeoJSON Feature 列表。
        // 2. 再统一写入目标文件，供后续 Linux 切片服务直接消费。
        List<Map<String, Object>> features = points.stream()
                .map(mapTileGeoJsonConverter::toFeature)
                .collect(Collectors.toList());
        Path outputPath = tilePathResolver.resolveGeoJsonPath(sourceEnum, batchNo);
        geoJsonWriter.writeFeatureCollection(outputPath, features);
        return outputPath;
    }

    private MapTilePointDto toPointDto(MapSourceEnum source, String batchNo, HistoryMapGraphNodeDO nodeDataObject) {
        MapTilePointDto pointDto = new MapTilePointDto();
        pointDto.setSource(source.getDisplayName());
        pointDto.setNodeId(nodeDataObject.getNodeId());
        pointDto.setBmDeviceType(nodeDataObject.getBmDeviceType());
        pointDto.setBatchNo(batchNo);
        pointDto.setCallsign(nodeDataObject.getCallsign());
        pointDto.setLocation(nodeDataObject.getLocation());
        pointDto.setCountry(nodeDataObject.getCountry());
        pointDto.setConnections(nodeDataObject.getConnections());
        pointDto.setLatitude(nodeDataObject.getLatitude());
        pointDto.setLongitude(nodeDataObject.getLongitude());
        return pointDto;
    }
}
