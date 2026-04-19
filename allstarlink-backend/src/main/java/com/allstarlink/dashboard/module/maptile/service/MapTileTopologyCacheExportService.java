package com.allstarlink.dashboard.module.maptile.service;

/**
 * 拓扑缓存导出服务。
 */
public interface MapTileTopologyCacheExportService {

    /**
     * 导出指定批次的拓扑缓存文件。
     *
     * @param batchNo 小时级批次号
     */
    void exportTopologyCache(String source, String batchNo);
}
