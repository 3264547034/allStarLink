package com.allstarlink.dashboard.module.maptile.service.impl;

import com.allstarlink.dashboard.module.maptile.model.dto.TileBuilderCommandDto;
import com.allstarlink.dashboard.module.maptile.service.MapTileBuildService;
import com.allstarlink.dashboard.module.maptile.service.MapTileGeoJsonExportService;
import com.allstarlink.dashboard.module.maptile.support.BatchNoResolver;
import com.allstarlink.dashboard.module.maptile.support.TileBuilderCommandExecutor;
import com.allstarlink.dashboard.module.maptile.support.TilePathResolver;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

import java.nio.file.Path;

/**
 * 地图切片构建服务实现。
 */
@Slf4j
@Service
@RequiredArgsConstructor
public class MapTileBuildServiceImpl implements MapTileBuildService {

    private final BatchNoResolver batchNoResolver;

    private final MapTileGeoJsonExportService mapTileGeoJsonExportService;

    private final TileBuilderCommandExecutor tileBuilderCommandExecutor;

    private final TilePathResolver tilePathResolver;

    @Value("${map-tile.layer-name:allstarlink_points}")
    private String layerName;

    @Value("${map-tile.min-zoom:0}")
    private Integer minZoom;

    @Value("${map-tile.max-zoom:14}")
    private Integer maxZoom;

    @Value("${map-tile.timeout-seconds:120}")
    private Integer timeoutSeconds;

    @Override
    public void buildPreviousHourAllStarLinkTiles() {
        String batchNo = batchNoResolver.resolvePreviousHourBatchNo();
        buildBatch(batchNo);
    }

    @Override
    public void buildBatch(String batchNo) {
        // 1. 先在本机导出指定批次的 GeoJSON，确保 MySQL 查询和 GeoJSON 结构由后端统一控制。
        // 2. 再把本机导出的 GeoJSON 上传到 Linux 服务器，保证远端切片服务能读取到同名文件。
        // 3. 最后调用 Linux 切片接口，由 Linux 本机执行 docker exec 完成 tippecanoe 切片。
        Path geoJsonPath = mapTileGeoJsonExportService.exportGeoJson(batchNo);
        tileBuilderCommandExecutor.uploadGeoJson(batchNo, geoJsonPath);
        tileBuilderCommandExecutor.buildBatch(createCommand(batchNo, geoJsonPath));

        log.info("地图切片任务执行完成，batchNo={}, geoJsonPath={}", batchNo, geoJsonPath);
    }

    /**
     * 组装远端切片命令参数。
     *
     * @param batchNo     小时级批次号
     * @param geoJsonPath 本机导出的 GeoJSON 路径
     * @return 远端切片命令参数
     */
    private TileBuilderCommandDto createCommand(String batchNo, Path geoJsonPath) {
        TileBuilderCommandDto commandDto = new TileBuilderCommandDto();
        commandDto.setBatchNo(batchNo);
        commandDto.setInputPath(geoJsonPath);
        commandDto.setOutputDir(tilePathResolver.resolveTileDirectory());
        commandDto.setLayerName(layerName);
        commandDto.setMinZoom(minZoom);
        commandDto.setMaxZoom(maxZoom);
        commandDto.setTimeoutSeconds(timeoutSeconds);
        return commandDto;
    }
}
