package com.allstarlink.dashboard.module.maptile.service.impl;

import com.allstarlink.dashboard.module.maptile.converter.MapTileGeoJsonConverter;
import com.allstarlink.dashboard.module.maptile.dao.mapper.MapTilePointMapper;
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

    private final MapTilePointMapper mapTilePointMapper;

    private final MapTileGeoJsonConverter mapTileGeoJsonConverter;

    private final GeoJsonWriter geoJsonWriter;

    private final TilePathResolver tilePathResolver;

    @Override
    public List<MapTilePointDto> queryPoints(String batchNo) {
        return mapTilePointMapper.selectPointsByBatchNo(batchNo);
    }

    @Override
    public Path exportGeoJson(String batchNo) {
        List<MapTilePointDto> points = queryPoints(batchNo);
        if (points.isEmpty()) {
            throw new IllegalStateException("指定批次没有可用于切片的历史点数据");
        }

        // 1. 先把数据库查询结果转换为标准 GeoJSON Feature 列表。
        // 2. 再统一写入目标文件，供后续 tile-builder 命令直接消费。
        List<Map<String, Object>> features = points.stream()
                .map(mapTileGeoJsonConverter::toFeature)
                .collect(Collectors.toList());
        Path outputPath = tilePathResolver.resolveGeoJsonPath(batchNo);
        geoJsonWriter.writeFeatureCollection(outputPath, features);
        return outputPath;
    }
}
