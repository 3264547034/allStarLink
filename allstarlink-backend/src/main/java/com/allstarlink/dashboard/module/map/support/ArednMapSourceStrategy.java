package com.allstarlink.dashboard.module.map.support;

import com.allstarlink.dashboard.module.map.dao.mapper.HistoryMapBatchMapper;
import com.allstarlink.dashboard.module.map.enums.MapSourceEnum;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;

import java.util.List;

/**
 * AREDN 地图数据源策略。
 */
@Component
public class ArednMapSourceStrategy implements MapSourceStrategy {

    private final HistoryMapBatchMapper historyMapBatchMapper;

    @Value("${map.history.aredn.tile-url-pattern:/tiles/aredn/{batchNo}/{z}/{x}/{y}.pbf}")
    private String tileUrlPattern;

    @Value("${map.history.aredn.layer-name:aredn_points}")
    private String layerName;

    @Value("${map.history.aredn.min-zoom:0}")
    private Integer minZoom;

    @Value("${map.history.aredn.max-zoom:14}")
    private Integer maxZoom;

    @Value("${map.history.aredn.default-center-lng:-98.5795}")
    private Double defaultCenterLng;

    @Value("${map.history.aredn.default-center-lat:39.8283}")
    private Double defaultCenterLat;

    @Value("${map.history.aredn.default-zoom:4}")
    private Integer defaultZoom;

    public ArednMapSourceStrategy(HistoryMapBatchMapper historyMapBatchMapper) {
        this.historyMapBatchMapper = historyMapBatchMapper;
    }

    @Override
    public MapSourceEnum getSource() {
        return MapSourceEnum.AREDN;
    }

    @Override
    public List<String> listBatchNosByDateKey(String dateKey) {
        return historyMapBatchMapper.selectArednBatchNosByDateKey(dateKey);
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
