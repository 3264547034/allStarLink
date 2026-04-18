package com.allstarlink.dashboard.module.maptile.support;

import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.stereotype.Component;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * GeoJSON 文件写入器。
 */
@Component
public class GeoJsonWriter {

    private final ObjectMapper objectMapper = new ObjectMapper();

    public void writeFeatureCollection(Path outputPath, List<Map<String, Object>> features) {
        try {
            Files.createDirectories(outputPath.getParent());
            Map<String, Object> geoJson = new LinkedHashMap<>();
            geoJson.put("type", "FeatureCollection");
            geoJson.put("features", features);
            objectMapper.writeValue(outputPath.toFile(), geoJson);
        } catch (IOException exception) {
            throw new RuntimeException("写入 GeoJSON 文件失败: " + outputPath, exception);
        }
    }
}
