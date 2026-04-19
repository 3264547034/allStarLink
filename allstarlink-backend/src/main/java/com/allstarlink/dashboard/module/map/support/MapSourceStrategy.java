package com.allstarlink.dashboard.module.map.support;

import com.allstarlink.dashboard.module.map.enums.MapSourceEnum;

import java.util.List;

/**
 * 地图数据源总策略接口。
 */
public interface MapSourceStrategy {

    /**
     * 返回当前策略支持的数据源。
     *
     * @return 数据源枚举
     */
    MapSourceEnum getSource();

    /**
     * 查询指定日期下可用的小时批次。
     *
     * @param dateKey 日期前缀，格式 yyyyMMdd
     * @return 批次号列表
     */
    List<String> listBatchNosByDateKey(String dateKey);

    /**
     * 构建指定批次的瓦片地址。
     *
     * @param batchNo 小时级批次号
     * @return 瓦片地址
     */
    String buildTileUrl(String batchNo);

    /**
     * 返回切片图层名称。
     *
     * @return 图层名称
     */
    String getLayerName();

    /**
     * 返回最小缩放级别。
     *
     * @return 最小缩放级别
     */
    Integer getMinZoom();

    /**
     * 返回最大缩放级别。
     *
     * @return 最大缩放级别
     */
    Integer getMaxZoom();

    /**
     * 返回默认中心点经度。
     *
     * @return 默认中心点经度
     */
    Double getDefaultCenterLng();

    /**
     * 返回默认中心点纬度。
     *
     * @return 默认中心点纬度
     */
    Double getDefaultCenterLat();

    /**
     * 返回默认缩放级别。
     *
     * @return 默认缩放级别
     */
    Integer getDefaultZoom();
}
