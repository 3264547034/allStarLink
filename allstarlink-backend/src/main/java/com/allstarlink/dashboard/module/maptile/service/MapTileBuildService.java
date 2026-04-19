package com.allstarlink.dashboard.module.maptile.service;

/**
 * 地图切片构建服务。
 */
public interface MapTileBuildService {

    /**
     * 构建上一小时的历史点切片。
     */
    void buildPreviousHourAllStarLinkTiles();

    /**
     * 构建上一小时的历史点切片。
     *
     * @param source 数据源路由标识
     */
    void buildPreviousHourTiles(String source);

    /**
     * 构建指定批次的历史点切片。
     *
     * @param batchNo 小时级批次号，格式为 yyyyMMddHH
     */
    void buildBatch(String batchNo);

    /**
     * 构建指定数据源与批次的历史点切片。
     *
     * @param source  数据源路由标识
     * @param batchNo 小时级批次号，格式为 yyyyMMddHH
     */
    void buildBatch(String source, String batchNo);
}
