package com.allstarlink.dashboard.module.maptile.model.dto;

import lombok.Data;

import java.nio.file.Path;

/**
 * tile-builder 命令参数对象。
 */
@Data
public class TileBuilderCommandDto {

    private String executable;

    private String action;

    private String source;

    private String batchNo;

    private Path inputPath;

    private Path outputDir;

    private String layerName;

    private Integer minZoom;

    private Integer maxZoom;

    private Integer timeoutSeconds;
}
