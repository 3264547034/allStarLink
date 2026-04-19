package com.allstarlink.dashboard.module.maptile.converter;

import com.allstarlink.dashboard.module.maptile.model.dto.MapTilePointDto;
import org.springframework.stereotype.Component;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.HashMap;
import java.util.Map;

/**
 * 历史点 DTO 转 GeoJSON Feature 转换器。
 */
@Component
public class MapTileGeoJsonConverter {

    public Map<String, Object> toFeature(MapTilePointDto dto) {
        Map<String, Object> properties = new HashMap<>();
        properties.put("source", dto.getSource());
        properties.put("batchNo", dto.getBatchNo());
        properties.put("nodeId", dto.getNodeId());
        properties.put("bmDeviceType", dto.getBmDeviceType());
        properties.put("callsign", dto.getCallsign());
        properties.put("connections", dto.getConnections());
        properties.put("country", dto.getCountry());
        properties.put("location", dto.getLocation());
        properties.put("siteName", dto.getSiteName());
        properties.put("frequency", dto.getFrequency());
        properties.put("tone", dto.getTone());
        properties.put("connectionLevel", calcConnectionLevel(dto.getConnections()));
        properties.put("isHubLike", dto.getConnections() != null && dto.getConnections() >= 5);

        Map<String, Object> geometry = new LinkedHashMap<>();
        geometry.put("type", "Point");
        ArrayList<Object> coordinates = new ArrayList<>();
        coordinates.add(dto.getLongitude());
        coordinates.add(dto.getLatitude());
        geometry.put("coordinates", coordinates);

        Map<String, Object> feature = new LinkedHashMap<>();
        feature.put("type", "Feature");
        feature.put("id", dto.getBatchNo() + ":" + dto.getNodeId());
        feature.put("geometry", geometry);
        feature.put("properties", properties);
        return feature;
    }

    private int calcConnectionLevel(Integer connections) {
        int value = connections == null ? 0 : connections;
        if (value <= 0) {
            return 0;
        }
        if (value <= 2) {
            return 1;
        }
        if (value <= 5) {
            return 2;
        }
        return 3;
    }
}
