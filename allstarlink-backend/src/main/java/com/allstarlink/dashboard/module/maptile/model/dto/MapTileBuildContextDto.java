package com.allstarlink.dashboard.module.maptile.model.dto;

import lombok.Data;

import java.nio.file.Path;

/**
 * 单批次切片构建上下文。
 */
@Data
public class MapTileBuildContextDto {

    private String source;

    private String batchNo;

    private Path tileDirectory;

    private Path geoJsonPath;

    private Path mbtilesPath;

    private String layerName;

    private Integer minZoom;

    private Integer maxZoom;
}
