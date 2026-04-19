package com.allstarlink.dashboard.module.map.support;

import com.allstarlink.dashboard.module.map.dao.mapper.HistoryMapBatchMapper;
import com.allstarlink.dashboard.module.map.enums.MapSourceEnum;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;

import java.util.List;

/**
 * AllStarLink 地图数据源策略。
 */
@Component
public class AllStarLinkMapSourceStrategy implements MapSourceStrategy {

    private final HistoryMapBatchMapper historyMapBatchMapper;

    @Value("${map.history.allstarlink.tile-url-pattern:/tiles/allstarlink/{batchNo}/{z}/{x}/{y}.pbf}")
    private String tileUrlPattern;

    @Value("${map.history.allstarlink.layer-name:allstarlink_points}")
    private String layerName;

    @Value("${map.history.allstarlink.min-zoom:0}")
    private Integer minZoom;

    @Value("${map.history.allstarlink.max-zoom:14}")
    private Integer maxZoom;

    @Value("${map.history.allstarlink.default-center-lng:0}")
    private Double defaultCenterLng;

    @Value("${map.history.allstarlink.default-center-lat:20}")
    private Double defaultCenterLat;

    @Value("${map.history.allstarlink.default-zoom:2}")
    private Integer defaultZoom;

    public AllStarLinkMapSourceStrategy(HistoryMapBatchMapper historyMapBatchMapper) {
        this.historyMapBatchMapper = historyMapBatchMapper;
    }

    @Override
    public MapSourceEnum getSource() {
        return MapSourceEnum.ALLSTARLINK;
    }

    @Override
    public List<String> listBatchNosByDateKey(String dateKey) {
        return historyMapBatchMapper.selectAllStarLinkBatchNosByDateKey(dateKey);
    }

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
