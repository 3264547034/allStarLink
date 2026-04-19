package com.allstarlink.dashboard.module.maptile.service;

import com.allstarlink.dashboard.module.maptile.model.dto.MapTilePointDto;

import java.nio.file.Path;
import java.util.List;

/**
 * GeoJSON 导出服务。
 */
public interface MapTileGeoJsonExportService {

    /**
     * 查询指定批次的历史点数据。
     *
     * @param batchNo 小时级批次号
     * @return 历史点列表
     */
    List<MapTilePointDto> queryPoints(String source, String batchNo);

    /**
     * 导出指定批次的 GeoJSON 文件。
     *
     * @param batchNo 小时级批次号
     * @return GeoJSON 文件路径
     */
    Path exportGeoJson(String source, String batchNo);
}
