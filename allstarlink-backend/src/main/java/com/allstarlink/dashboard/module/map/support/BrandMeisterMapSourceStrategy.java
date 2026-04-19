package com.allstarlink.dashboard.module.map.support;

import com.allstarlink.dashboard.module.map.dao.mapper.HistoryMapBatchMapper;
import com.allstarlink.dashboard.module.map.enums.MapSourceEnum;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;

import java.util.List;

/**
 * BrandMeister 地图数据源策略。
 */
@Component
public class BrandMeisterMapSourceStrategy implements MapSourceStrategy {

    private final HistoryMapBatchMapper historyMapBatchMapper;

    @Value("${map.history.brandmeister.tile-url-pattern:/tiles/brandmeister/{batchNo}/{z}/{x}/{y}.pbf}")
    private String tileUrlPattern;

    @Value("${map.history.brandmeister.layer-name:brandmeister_points}")
    private String layerName;

    @Value("${map.history.brandmeister.min-zoom:0}")
    private Integer minZoom;

    @Value("${map.history.brandmeister.max-zoom:14}")
    private Integer maxZoom;

    @Value("${map.history.brandmeister.default-center-lng:0}")
    private Double defaultCenterLng;

    @Value("${map.history.brandmeister.default-center-lat:20}")
    private Double defaultCenterLat;

    @Value("${map.history.brandmeister.default-zoom:2}")
    private Integer defaultZoom;

    public BrandMeisterMapSourceStrategy(HistoryMapBatchMapper historyMapBatchMapper) {
        this.historyMapBatchMapper = historyMapBatchMapper;
    }

    /**
     * 返回当前策略对应的地图数据源。
     *
     * @return BrandMeister 数据源枚举
     */
    @Override
    public MapSourceEnum getSource() {
        return MapSourceEnum.BRANDMEISTER;
    }

    /**
     * 查询指定日期下可用的 BrandMeister 历史批次。
     *
     * @param dateKey 日期前缀，格式 yyyyMMdd
     * @return 批次号列表
     */
    @Override
    public List<String> listBatchNosByDateKey(String dateKey) {
        return historyMapBatchMapper.selectBrandMeisterBatchNosByDateKey(dateKey);
    }

    /**
     * 构建指定批次的 BrandMeister 瓦片地址。
     *
     * @param batchNo 小时级批次号
     * @return 瓦片地址
     */
    @Override
    public String buildTileUrl(String batchNo) {
        return tileUrlPattern.replace("{batchNo}", batchNo);
    }

    @Override
    public String getLayerName() {
        return layerName;
    }

    @Override
    public Integer getMinZoom() {
        return minZoom;
    }

    @Override
    public Integer getMaxZoom() {
        return maxZoom;
    }

    @Override
    public Double getDefaultCenterLng() {
        return defaultCenterLng;
    }

    @Override
    public Double getDefaultCenterLat() {
        return defaultCenterLat;
    }

    @Override
    public Integer getDefaultZoom() {
        return defaultZoom;
    }
}
