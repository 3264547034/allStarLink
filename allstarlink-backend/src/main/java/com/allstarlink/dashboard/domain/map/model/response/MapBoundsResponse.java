package com.allstarlink.dashboard.domain.map.model.response;

import lombok.Data;

import java.util.Collections;
import java.util.List;

@Data
public class MapBoundsResponse {

    private long totalMatched;

    private long totalMappable;

    private boolean degraded;

    private String message;

    private List<MapPointResponse> items = Collections.emptyList();
}
